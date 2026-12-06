/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { useCallback, useEffect, useState } from 'react';
import { LayoutShell } from './components/ui/LayoutShell';
import { DemandPredictorPage } from './pages/DemandPredictorPage';
import { ExplainabilityPage } from './pages/ExplainabilityPage';
import { HistoricalAnalysisPage } from './pages/HistoricalAnalysisPage';
import { OverviewPage } from './pages/OverviewPage';
import { ShockMonitorPage } from './pages/ShockMonitorPage';
import { WhatIfSimulationPage } from './pages/WhatIfSimulationPage';
import { apiService } from './services/api';
import { DEMO_DEFAULT_TARGET_DATE } from './services/mockData';
import type { ApiDataMode } from './types/api';
import type { PageId, SelectedPredictionContext } from './types/navigation';

export default function App() {
  const [activePage, setActivePage] = useState<PageId>('overview');
  const [dataMode, setDataMode] = useState<ApiDataMode>('demo');
  const [isDark, setIsDark] = useState<boolean>(false);

  const [selectedContext, setSelectedContext] =
    useState<SelectedPredictionContext>({
      item_id: '1',
      store_id: '1',
      target_date: DEMO_DEFAULT_TARGET_DATE,
    });

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [isDark]);

  const handleToggleDataMode = useCallback((nextMode: ApiDataMode) => {
    apiService.setMode(nextMode);
    setDataMode(nextMode);
  }, []);

  const handleSwitchToDemo = useCallback(() => {
    apiService.setMode('demo');
    setDataMode('demo');
  }, []);

  const handleInspectPrediction = useCallback(
    (ctx: SelectedPredictionContext, destination: PageId = 'explainability') => {
      setSelectedContext(ctx);
      setActivePage(destination);
    },
    []
  );

  return (
    <LayoutShell
      activePage={activePage}
      onNavigate={setActivePage}
      dataMode={dataMode}
      onToggleDataMode={handleToggleDataMode}
      isDark={isDark}
      onToggleTheme={() => setIsDark((prev) => !prev)}
    >
      {activePage === 'overview' ? (
        <OverviewPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          onInspectPrediction={handleInspectPrediction}
          onNavigate={setActivePage}
        />
      ) : null}

      {activePage === 'predictor' ? (
        <DemandPredictorPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          selectedContext={selectedContext}
          onUpdateContext={setSelectedContext}
          onNavigate={setActivePage}
        />
      ) : null}

      {activePage === 'explainability' ? (
        <ExplainabilityPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          selectedContext={selectedContext}
          onUpdateContext={setSelectedContext}
          onNavigate={setActivePage}
        />
      ) : null}

      {activePage === 'monitor' ? (
        <ShockMonitorPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          onInspectPrediction={handleInspectPrediction}
        />
      ) : null}

      {activePage === 'history' ? (
        <HistoricalAnalysisPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          selectedContext={selectedContext}
          onUpdateContext={setSelectedContext}
        />
      ) : null}

      {activePage === 'what-if' ? (
        <WhatIfSimulationPage
          dataMode={dataMode}
          onSwitchToDemo={handleSwitchToDemo}
          selectedContext={selectedContext}
          onUpdateContext={setSelectedContext}
        />
      ) : null}
    </LayoutShell>
  );
}
