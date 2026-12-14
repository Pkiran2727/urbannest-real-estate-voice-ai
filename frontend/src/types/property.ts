export interface Project {
  project_id: string;
  project_name: string;
  location: string;
  city: string;
  property_type: string;
  configurations: string;
  possession: string;
  status: string;
  base_price_lakh: number;
  amenities: string;
  nearby: string;
  description: string;
}

export interface ProjectUnitSummary {
  unit_type: string;
  status: string;
  count: number;
  min_price: number;
  max_price: number;
}

export interface PricingHistoryRow {
  pricing_id: string;
  project_id: string;
  unit_type: string;
  effective_date: string;
  price: number;
  currency: string;
}

export interface ProjectDetailResponse {
  project: Project;
  units_summary: ProjectUnitSummary[];
  recent_pricing: PricingHistoryRow[];
}

export interface BrochureSearchResult {
  text: string;
  source_file?: string;
  page?: number;
  score?: number;
}
