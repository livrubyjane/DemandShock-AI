import {
  ApiDataMode,
  ApiResult,
  ApiServiceError,
  AlertsQuery,
  AlertsResponse,
  ExplainRequest,
  ExplainResponse,
  GlobalImportanceResponse,
  HealthResponse,
  HistoryQuery,
  AggregateQuery,
  AggregateResponse,
  Highlights,
  HistoryResponse,
  MetadataResponse,
  PredictRequest,
  PredictResponse,
  WhatIfRequest,
  WhatIfResponse,
} from '../types/api';
import {
  DEMO_HEALTH,
  DEMO_METADATA,
  buildDemoAlerts,
  buildDemoExplain,
  buildDemoHistory,
  buildDemoPredict,
  buildDemoWhatIf,
  getDemoGlobalImportance,
} from './mockData';

const DEFAULT_BASE_URL = 'http://localhost:8000';

export function getApiBaseUrl(): string {
  const envUrl = import.meta.env.VITE_API_BASE_URL as string | undefined;
  return (envUrl && envUrl.trim()) || DEFAULT_BASE_URL;
}

class DemandShockApiService {
  private mode: ApiDataMode = 'live';

  getMode(): ApiDataMode {
    return this.mode;
  }

  setMode(nextMode: ApiDataMode): void {
    this.mode = nextMode;
  }

  private async requestJson<T>(
    path: string,
    init?: RequestInit
  ): Promise<T> {
    const baseUrl = getApiBaseUrl().replace(/\/+$/, '');
    const url = `${baseUrl}${path}`;

    let response: Response;
    try {
      response = await fetch(url, {
        ...init,
        headers: {
          'Content-Type': 'application/json',
          ...(init?.headers ?? {}),
        },
      });
    } catch (err) {
      throw new ApiServiceError(
        `Cannot reach FastAPI backend at ${baseUrl}. Ensure the server is running or switch to Demo Mode.`,
        0,
        err instanceof Error ? err.message : 'Network error'
      );
    }

    if (!response.ok) {
      let detail = response.statusText;
      try {
        const body = await response.json();
        if (body?.detail) {
          detail =
            typeof body.detail === 'string'
              ? body.detail
              : JSON.stringify(body.detail);
        }
      } catch {
        // Ignore JSON parse error on error response
      }
      throw new ApiServiceError(
        `Backend error (${response.status}): ${detail || 'Request failed'}`,
        response.status,
        detail
      );
    }

    return (await response.json()) as T;
  }

  private async simulateDemoDelay(): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, 160));
  }

  async getHealth(): Promise<ApiResult<HealthResponse>> {
    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: DEMO_HEALTH, isDemo: true };
    }
    const data = await this.requestJson<HealthResponse>('/health');
    return { data, isDemo: false };
  }

  async getMetadata(): Promise<ApiResult<MetadataResponse>> {
    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: DEMO_METADATA, isDemo: true };
    }
    const data = await this.requestJson<MetadataResponse>('/metadata');
    return { data, isDemo: false };
  }

  async predictDemand(
    payload: PredictRequest
  ): Promise<ApiResult<PredictResponse>> {
    if (!payload.item_id || !payload.store_id || !payload.target_date) {
      throw new ApiServiceError(
        'Product, store, and target forecast date are required.',
        422
      );
    }

    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      const validItem = DEMO_METADATA.products.some(
        (p) => p.item_id === payload.item_id
      );
      const validStore = DEMO_METADATA.stores.some(
        (s) => s.store_id === payload.store_id
      );
      if (!validItem || !validStore) {
        throw new ApiServiceError(
          'Unknown item_id or store_id in demo dataset.',
          404
        );
      }
      return {
        data: buildDemoPredict(
          payload.item_id,
          payload.store_id,
          payload.target_date
        ),
        isDemo: true,
      };
    }

    const data = await this.requestJson<PredictResponse>('/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    return { data, isDemo: false };
  }

  async explainPrediction(
    payload: ExplainRequest
  ): Promise<ApiResult<ExplainResponse>> {
    if (!payload.item_id || !payload.store_id || !payload.target_date) {
      throw new ApiServiceError(
        'Product, store, and target date are required to explain a forecast.',
        422
      );
    }

    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return {
        data: buildDemoExplain(
          payload.item_id,
          payload.store_id,
          payload.target_date
        ),
        isDemo: true,
      };
    }

    const data = await this.requestJson<ExplainResponse>('/explain', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    return { data, isDemo: false };
  }

  async getAlerts(
    query: AlertsQuery = {}
  ): Promise<ApiResult<AlertsResponse>> {
    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: buildDemoAlerts(query), isDemo: true };
    }

    const params = new URLSearchParams();
    if (query.store_id) params.set('store_id', query.store_id);
    if (query.category) params.set('category', query.category);
    if (query.shock_label) params.set('shock_label', query.shock_label);
    if (query.target_date) params.set('target_date', query.target_date);
    if (query.limit) params.set('limit', String(query.limit));
    const qs = params.toString();

    const data = await this.requestJson<AlertsResponse>(
      `/alerts${qs ? `?${qs}` : ''}`
    );
    return { data, isDemo: false };
  }

  async getHistory(query: HistoryQuery): Promise<ApiResult<HistoryResponse>> {
    if (!query.item_id || !query.store_id || !query.start_date || !query.end_date) {
      throw new ApiServiceError(
        'item_id, store_id, start_date, and end_date are required.',
        422
      );
    }

    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: buildDemoHistory(query), isDemo: true };
    }

    const params = new URLSearchParams({
      item_id: query.item_id,
      store_id: query.store_id,
      start_date: query.start_date,
      end_date: query.end_date,
    });
    const data = await this.requestJson<HistoryResponse>(
      `/history?${params.toString()}`
    );
    return { data, isDemo: false };
  }

  async getHighlights(): Promise<ApiResult<Highlights>> {
    const data = await this.requestJson<Highlights>('/highlights');
    return { data, isDemo: false };
  }

  /** Live only: daily totals (forecast vs actual) summed over all products in scope. */
  async getAggregate(query: AggregateQuery): Promise<ApiResult<AggregateResponse>> {
    const params = new URLSearchParams();
    if (query.store_id) params.set('store_id', query.store_id);
    if (query.domain) params.set('domain', query.domain);
    if (query.start_date) params.set('start_date', query.start_date);
    if (query.end_date) params.set('end_date', query.end_date);
    const data = await this.requestJson<AggregateResponse>(`/aggregate?${params.toString()}`);
    return { data, isDemo: false };
  }

  async simulateWhatIf(
    payload: WhatIfRequest
  ): Promise<ApiResult<WhatIfResponse>> {
    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: buildDemoWhatIf(payload), isDemo: true };
    }

    const data = await this.requestJson<WhatIfResponse>('/what-if', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    return { data, isDemo: false };
  }

  async getGlobalFeatureImportanceSummary(
    targetDate?: string
  ): Promise<
    ApiResult<Array<{ feature: string; mean_abs_shap: number }>>
  > {
    if (this.mode === 'demo') {
      await this.simulateDemoDelay();
      return { data: getDemoGlobalImportance(targetDate), isDemo: true };
    }

    // Live mode: real mean |SHAP| computed offline from the trained model on a documented validation sample.
    const data = await this.requestJson<GlobalImportanceResponse>('/explain/global?top_k=15');
    return {
      data: data.features.map((f) => ({
        feature: f.feature,
        mean_abs_shap: Number(f.mean_abs_shap.toFixed(2)),
      })),
      isDemo: false,
    };
  }
}

export const apiService = new DemandShockApiService();
