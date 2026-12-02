from typing import TypedDict, Optional, List, Dict, Any
import uuid
from langgraph.graph import StateGraph, END
from .db import connect
from .tools import tool_check_eligibility, tool_get_property_details, tool_search_property_documents
from .voice import llm_reply, generate_voice_audio, detect_language
from .qualification import Qualification, extract_qualification_from_text, save_outcome

class CallWorkflowState(TypedDict, total=False):
    lead_id: str
    user_text: str
    call_attempt_id: str
    lead_data: Dict[str, Any]
    eligible: bool
    gate_reason: str
    language: str
    selected_project: str
    property_context: str
    assistant_text: str
    assistant_audio_path: Optional[str]
    turns: List[Dict[str, str]]
    extracted_requirements: Dict[str, Any]
    interest_classification: str
    status: str
    site_visit_requested: bool
    callback_at: Optional[str]
    human_review_required: bool
    summary: str
    crm_updated: bool
    completed: bool

# --- Node 1: load_lead ---
def node_load_lead(state: CallWorkflowState) -> Dict[str, Any]:
    lead_id = state.get("lead_id", "")
    with connect() as c:
        row = c.execute("SELECT * FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        if not row:
            return {"eligible": False, "gate_reason": "lead_not_found", "lead_data": {}}
        return {"lead_data": dict(row)}

# --- Node 2: validate_lead ---
def node_validate_lead(state: CallWorkflowState) -> Dict[str, Any]:
    ld = state.get("lead_data", {})
    if not ld:
        return {"eligible": False, "gate_reason": "lead_not_found"}
    if ld.get("is_synthetic") != 1:
        return {"eligible": False, "gate_reason": "non_synthetic_record_blocked"}
    return {"eligible": True}

# --- Node 3: consent_check ---
def node_consent_check(state: CallWorkflowState) -> Dict[str, Any]:
    ld = state.get("lead_data", {})
    if not state.get("eligible", False):
        return {"eligible": False}
    gate = tool_check_eligibility(state["lead_id"])
    return {
        "eligible": gate["eligible"],
        "gate_reason": gate["reason"],
        "language": ld.get("preferred_language", "Telugu") or "Telugu"
    }

def route_after_consent(state: CallWorkflowState) -> str:
    return "select_property" if state.get("eligible") else "blocked"

def node_blocked(state: CallWorkflowState) -> Dict[str, Any]:
    reason = state.get("gate_reason", "consent_suppression_gate")
    text = f"Simulation blocked by safety gate: Lead is not eligible ({reason}). Live dial or unverified contact prohibited."
    return {
        "assistant_text": text,
        "status": "FAILED",
        "completed": True
    }

# --- Node 4: select_property ---
def node_select_property(state: CallWorkflowState) -> Dict[str, Any]:
    user_text = state.get("user_text", "").lower()
    lead_project = state.get("lead_data", {}).get("project_interest", "")
    explicit_project = state.get("selected_project", "")

    selected = explicit_project or lead_project or "UrbanNest Heights"
    project_keywords = {
        "GreenVista": ("greenvista", "narsingi", "గ్రీన్విస్టా", "గ్రీన్ విస్టా", "నార్సింగి"),
        "UrbanNest Heights": ("heights", "kokapet", "కోకాపేట్", "కోకాపేట", "హైట్స్"),
        "SkyResidency": ("skyresidency", "tellapur", "తెల్లాపూర్", "తెల్లపూర్"),
        "LakeView Homes": ("lakeview", "miyapur", "మియాపూర్"),
        "RoyalVillas": ("royalvillas", "mokila", "మోకిల"),
        "MetroSquare": ("metrosquare", "gachibowli", "గచ్చిబౌలి"),
    }
    for proj_name, keywords in project_keywords.items():
        if any(kw in user_text for kw in keywords):
            selected = proj_name
            break

    return {"selected_project": selected}

# --- Node 5: property_rag ---
def node_property_rag(state: CallWorkflowState) -> Dict[str, Any]:
    project_name = state.get("selected_project", "UrbanNest Heights")
    facts = tool_get_property_details(project_name)
    user_text = state.get("user_text", "")
    docs = tool_search_property_documents(f"{project_name} {user_text}", limit=2)
    doc_snippets = "\n".join([d.get("text", "")[:150] for d in docs if "text" in d])

    context = f"Project: {project_name}\nStructured Facts: {facts}\nBrochure Snippets:\n{doc_snippets}"
    return {"property_context": context}

# --- Node 6: customer_interaction ---
def node_customer_interaction(state: CallWorkflowState) -> Dict[str, Any]:
    user_text = state.get("user_text", "")
    context = state.get("property_context", "")
    lang = detect_language(user_text) or state.get("language", "Telugu")
    turns = list(state.get("turns", []))

    reply = llm_reply(user_text, context, lang, turns)
    skip_audio = state.get("skip_audio", False)
    audio_path = None if skip_audio else generate_voice_audio(reply, lang)

    # Append turns
    turns.append({"role": "customer", "text": user_text})
    turns.append({"role": "assistant", "text": reply})

    return {
        "assistant_text": reply,
        "assistant_audio_path": audio_path,
        "language": lang,
        "turns": turns
    }

# --- Node 7: qualify_lead ---
def node_qualify_lead(state: CallWorkflowState) -> Dict[str, Any]:
    turns = state.get("turns", [])
    qual = extract_qualification_from_text(turns)
    return {
        "extracted_requirements": {
            "budget_min": qual.budget_min,
            "budget_max": qual.budget_max,
            "preferred_location": qual.preferred_location,
            "bhk": qual.bhk,
            "purchase_timeline": qual.purchase_timeline,
            "project_name": qual.project_name or state.get("selected_project")
        },
        "site_visit_requested": qual.site_visit_requested,
        "status": qual.status,
        "interest_classification": qual.interest,
        "summary": qual.summary
    }

# --- Node 8: classify_interest ---
def node_classify_interest(state: CallWorkflowState) -> Dict[str, Any]:
    interest = state.get("interest_classification", "UNKNOWN")
    return {"interest_classification": interest}

# --- Node 9: human_handoff ---
def node_human_handoff(state: CallWorkflowState) -> Dict[str, Any]:
    status = state.get("status", "COMPLETED")
    needs_human = (status == "HUMAN_HANDOFF")
    return {"human_review_required": needs_human}

# --- Node 10: update_crm ---
def node_update_crm(state: CallWorkflowState) -> Dict[str, Any]:
    lead_id = state.get("lead_id", "")
    turns = state.get("turns", [])
    transcript = "\n".join([f"{t['role'].upper()}: {t['text']}" for t in turns])
    status = state.get("status", "COMPLETED")
    interest = state.get("interest_classification", "UNKNOWN")
    reqs = state.get("extracted_requirements", {})

    q = Qualification(
        status=status,
        interest=interest,
        budget_min=reqs.get("budget_min"),
        budget_max=reqs.get("budget_max"),
        preferred_location=reqs.get("preferred_location"),
        bhk=reqs.get("bhk"),
        purchase_timeline=reqs.get("purchase_timeline"),
        project_name=reqs.get("project_name"),
        site_visit_requested=state.get("site_visit_requested", False),
        language_used=state.get("language", "Telugu"),
        summary=state.get("summary", ""),
        transcript=transcript,
        audio_path=state.get("assistant_audio_path"),
        human_review_required=state.get("human_review_required", False)
    )

    try:
        saved = save_outcome(lead_id, q)
        return {"call_attempt_id": saved["attempt_id"], "crm_updated": True}
    except Exception as e:
        return {"crm_updated": False, "gate_reason": f"CRM update failed: {e}"}

# --- Node 11: complete_call ---
def node_complete_call(state: CallWorkflowState) -> Dict[str, Any]:
    return {"completed": True}

def build_workflow_graph():
    g = StateGraph(CallWorkflowState)
    g.add_node("load_lead", node_load_lead)
    g.add_node("validate_lead", node_validate_lead)
    g.add_node("consent_check", node_consent_check)
    g.add_node("blocked", node_blocked)
    g.add_node("select_property", node_select_property)
    g.add_node("property_rag", node_property_rag)
    g.add_node("customer_interaction", node_customer_interaction)
    g.add_node("qualify_lead", node_qualify_lead)
    g.add_node("classify_interest", node_classify_interest)
    g.add_node("human_handoff", node_human_handoff)
    g.add_node("update_crm", node_update_crm)
    g.add_node("complete_call", node_complete_call)

    g.set_entry_point("load_lead")
    g.add_edge("load_lead", "validate_lead")
    g.add_edge("validate_lead", "consent_check")
    g.add_conditional_edges("consent_check", route_after_consent, {
        "select_property": "select_property",
        "blocked": "blocked"
    })
    g.add_edge("blocked", END)
    g.add_edge("select_property", "property_rag")
    g.add_edge("property_rag", "customer_interaction")
    g.add_edge("customer_interaction", "qualify_lead")
    g.add_edge("qualify_lead", "classify_interest")
    g.add_edge("classify_interest", "human_handoff")
    g.add_edge("human_handoff", "update_crm")
    g.add_edge("update_crm", "complete_call")
    g.add_edge("complete_call", END)

    return g.compile()

workflow_graph = build_workflow_graph()

def run_simulation(lead_id: str, user_text: str, project_name: str = "", turns: Optional[List[Dict[str, str]]] = None, language: str = "Telugu", skip_audio: bool = False) -> Dict[str, Any]:
    """Execute a single conversational turn through the 11-node agent graph."""
    state = workflow_graph.invoke({
        "lead_id": lead_id,
        "user_text": user_text,
        "selected_project": project_name,
        "turns": turns or [],
        "language": language,
        "skip_audio": skip_audio
    })
    return state

def finalize_simulated_call(lead_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    q = Qualification.model_validate(payload)
    saved = save_outcome(lead_id, q)
    return {**saved, "status": q.status, "interest": q.interest}

def run_full_call_simulation(lead_id: str, dialog_turns: Optional[List[str]] = None, skip_audio: bool = False) -> Dict[str, Any]:
    """Execute an entire realistic multi-turn call simulation for a lead."""
    gate = tool_check_eligibility(lead_id)
    if not gate["eligible"]:
        return {
            "lead_id": lead_id,
            "eligible": False,
            "reason": gate["reason"],
            "status": "BLOCKED"
        }

    default_turns = [
        "నమస్కారం! తెలుగులో మాట్లాడగలరా?",
        "కోకాపేట్ లో 3 BHK అపార్ట్‌మెంట్స్ ఏమైనా ఉన్నాయా?",
        "నా బడ్జెట్ సుమారు ₹1 కోటి. ధర ఎంత ఉంటుంది?",
        "ఈ ఆదివారం సైట్ విజిట్ ప్లాన్ చేయగలరా?"
    ]
    script = dialog_turns or default_turns

    turns = []
    final_state = {}
    for utterance in script:
        final_state = run_simulation(lead_id, utterance, turns=turns, skip_audio=skip_audio)
        turns = final_state.get("turns", [])
        # If DND or Not Interested triggered, break early
        if final_state.get("status") in ("DO_NOT_CALL", "NOT_INTERESTED"):
            break

    return {
        "lead_id": lead_id,
        "eligible": True,
        "attempt_id": final_state.get("call_attempt_id"),
        "status": final_state.get("status"),
        "interest": final_state.get("interest_classification"),
        "summary": final_state.get("summary"),
        "turns_count": len(turns),
        "transcript": final_state.get("turns", []),
        "extracted": final_state.get("extracted_requirements")
    }
