export type PageId =
  | 'overview'
  | 'predictor'
  | 'explainability'
  | 'monitor'
  | 'history'
  | 'what-if';

export interface SelectedPredictionContext {
  item_id: string;
  store_id: string;
  target_date: string;
}

export interface NavItem {
  id: PageId;
  label: string;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: 'overview',
    label: 'Overview',
    description: 'Coverage, model status & alerts summary',
  },
  {
    id: 'predictor',
    label: 'Demand Predictor',
    description: 'Item-store-day forecast & baseline comparison',
  },
  {
    id: 'explainability',
    label: 'Explainability',
    description: 'Why each forecast came out the way it did',
  },
  {
    id: 'monitor',
    label: 'Shock Monitor',
    description: 'Filtered deviation alerts across catalog',
  },
  {
    id: 'history',
    label: 'Historical Analysis',
    description: 'Observed sales, backtests & error metrics',
  },
  {
    id: 'what-if',
    label: 'What-if Simulation',
    description: 'Non-causal feature sensitivity scenarios',
  },
];
