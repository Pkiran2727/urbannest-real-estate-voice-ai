import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { OverviewPage } from "@/pages/OverviewPage";
import { LeadsPage } from "@/pages/LeadsPage";
import { LeadDetailPage } from "@/pages/LeadDetailPage";
import { CallStudioPage } from "@/pages/CallStudioPage";
import { CampaignsPage } from "@/pages/CampaignsPage";
import { PropertiesPage } from "@/pages/PropertiesPage";
import { TestingPage } from "@/pages/TestingPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { VentureShowcasePage } from "@/pages/VentureShowcasePage";
import { NotFoundPage } from "@/pages/NotFoundPage";

export const router = createBrowserRouter([
  {
    path: "/venture",
    element: <VentureShowcasePage />,
  },
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <OverviewPage /> },
      { path: "leads", element: <LeadsPage /> },
      { path: "leads/:leadId", element: <LeadDetailPage /> },
      { path: "call-studio", element: <CallStudioPage /> },
      { path: "campaigns", element: <CampaignsPage /> },
      { path: "properties", element: <PropertiesPage /> },
      { path: "testing", element: <TestingPage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);
