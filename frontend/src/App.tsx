import React, { useEffect, useState, Suspense, lazy } from 'react';
import type { SatelliteCropMeta, StormProfile } from './types';
import { fetchHealth, fetchSatelliteCrops, fetchStorms } from './api';
import { AppHeader } from './components/AppHeader';
import type { ActiveTab } from './components/AppNavigation';
import { AtmosphericAtlasScreen } from './components/AtmosphericAtlasScreen';
import { HistoricalReplayScreen } from './components/HistoricalReplayScreen';
import { SatelliteScreen } from './components/SatelliteScreen';
import { AIModelLabScreen } from './components/AIModelLabScreen';
import { DatasetExplorerScreen } from './components/DatasetExplorerScreen';
import { MethodologyScreen } from './components/MethodologyScreen';
import { DataModuleScreen } from './components/DataModuleScreen';
import { ReplayProvider } from './context/ReplayContext';
import { AlertCircle, RefreshCw, Loader2 } from 'lucide-react';

// Code-split 4.9MB CesiumJS bundle to keep initial Atmospheric Atlas instant
const AtmosphericEarth3DScreen = lazy(() =>
  import('./components/AtmosphericEarth3DScreen').then((m) => ({
    default: m.AtmosphericEarth3DScreen,
  }))
);

const VALID_TABS: ActiveTab[] = [
  'atlas',
  'ocean-atlas-3d',
  '3d-earth',
  'trajectory-studio',
  'satellite-laboratory',
  'model-observatory',
  'cyclone-explorer',
  'scientific-evidence',
  'data-module',
  'replay',
  'satellite',
  'lab',
  'forecast',
  'dataset',
  'overview',
  'methodology',
];

const getInitialTab = (): ActiveTab => {
  if (typeof window !== 'undefined' && window.location.hash) {
    const cleanHash = window.location.hash.replace('#', '').toLowerCase() as ActiveTab;
    if (VALID_TABS.includes(cleanHash)) {
      return cleanHash;
    }
  }
  return 'atlas';
};

export const App: React.FC = () => {
  const [activeTab, setActiveTabState] = useState<ActiveTab>(getInitialTab);
  const [storms, setStorms] = useState<StormProfile[]>([]);
  const [selectedStormName, setSelectedStormName] = useState<string>('BIPARJOY');
  const [satelliteCrops, setSatelliteCrops] = useState<SatelliteCropMeta[]>([]);
  const [systemConnected, setSystemConnected] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const setActiveTab = (tab: ActiveTab) => {
    setActiveTabState(tab);
    if (typeof window !== 'undefined') {
      window.location.hash = tab;
    }
  };

  useEffect(() => {
    const handleHash = () => {
      const cleanHash = window.location.hash.replace('#', '').toLowerCase() as ActiveTab;
      if (VALID_TABS.includes(cleanHash)) {
        setActiveTabState(cleanHash);
      }
    };
    window.addEventListener('hashchange', handleHash);
    return () => window.removeEventListener('hashchange', handleHash);
  }, []);

  // Initial data loading
  useEffect(() => {
    async function init() {
      try {
        setError(null);

        const [healthData, stormsData, cropsData] = await Promise.all([
          fetchHealth().catch(() => ({ status: 'OFFLINE' })),
          fetchStorms(),
          fetchSatelliteCrops().catch(() => []),
        ]);

        setSystemConnected(healthData.status === 'OPERATIONAL');
        setStorms(stormsData);
        setSatelliteCrops(cropsData);

        if (stormsData.length > 0) {
          const initialStorm =
            stormsData.find((s) => s.canonical_name === 'BIPARJOY') || stormsData[0];
          setSelectedStormName(initialStorm.canonical_name);
        }
      } catch (err: unknown) {
        console.error('Initialization failed:', err);
        setError(err instanceof Error ? err.message : 'Failed to connect to Vayumarg backend.');
        setSystemConnected(false);
      }
    }

    init();
  }, []);

  const hasSatelliteCrop = satelliteCrops.some(
    (c) => c.storm_name.toUpperCase() === selectedStormName.toUpperCase()
  );

  // Normalize active tab to one of primary screens
  const normalizedTab: 'atlas' | 'ocean-atlas-3d' | 'trajectory-studio' | 'satellite-laboratory' | 'model-observatory' | 'cyclone-explorer' | 'scientific-evidence' | 'data-module' =
    activeTab === 'data-module'
      ? 'data-module'
      : activeTab === 'atlas'
      ? 'atlas'
      : activeTab === 'ocean-atlas-3d' || activeTab === '3d-earth'
      ? 'ocean-atlas-3d'
      : activeTab === 'trajectory-studio' || activeTab === 'replay'
      ? 'trajectory-studio'
      : activeTab === 'satellite-laboratory' || activeTab === 'satellite'
      ? 'satellite-laboratory'
      : activeTab === 'model-observatory' || activeTab === 'lab' || activeTab === 'forecast'
      ? 'model-observatory'
      : activeTab === 'cyclone-explorer' || activeTab === 'dataset' || activeTab === 'overview'
      ? 'cyclone-explorer'
      : 'scientific-evidence';

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-surface text-on-surface">
      {/* Top Atmospheric Atlas Header Bar */}
      <AppHeader
        storms={storms}
        selectedStormName={selectedStormName}
        onSelectStorm={(name) => setSelectedStormName(name)}
        systemConnected={systemConnected}
        hasSatelliteCrop={hasSatelliteCrop}
        activeTab={normalizedTab}
        onSelectTab={(tab) => setActiveTab(tab)}
      />

      {/* Connectivity Error Banner if Disconnected */}
      {error && (
        <div className="bg-[#BA1A1A] text-white text-xs px-4 py-2 flex items-center justify-between z-40">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => window.location.reload()}
            className="flex items-center gap-1 font-mono text-[11px] underline hover:no-underline cursor-pointer"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      )}

      {/* Main Workspace wrapped in Shared Replay Context for 2D/3D Parity */}
      <ReplayProvider
        initialStormName={selectedStormName}
        onStormChange={(name) => setSelectedStormName(name)}
      >
        <div className="flex-1 flex overflow-hidden">
          {/* Dynamic Route Content */}
          <main className="flex-1 flex flex-col overflow-hidden relative">
            {normalizedTab === 'atlas' && (
              <AtmosphericAtlasScreen
                storms={storms}
                selectedStormName={selectedStormName}
                onSelectStorm={(name) => setSelectedStormName(name)}
                onNavigate={(tab) => setActiveTab(tab as ActiveTab)}
              />
            )}

            {normalizedTab === 'ocean-atlas-3d' && (
              <Suspense
                fallback={
                  <div className="w-full h-full flex flex-col items-center justify-center bg-[#05080A] text-[#FAF9F4] font-mono text-sm gap-3">
                    <Loader2 className="w-8 h-8 text-[#3D7D7A] animate-spin" />
                    <span className="tracking-widest uppercase text-xs text-[#878F93]">
                      Initializing CesiumJS 3D Atmospheric Engine...
                    </span>
                  </div>
                }
              >
                <AtmosphericEarth3DScreen
                  storms={storms}
                  selectedStormName={selectedStormName}
                  onSelectStorm={(name) => setSelectedStormName(name)}
                  onSwitchTo2D={() => setActiveTab('trajectory-studio')}
                  onNavigateToSatelliteLab={() => setActiveTab('satellite-laboratory')}
                />
              </Suspense>
            )}

            {normalizedTab === 'trajectory-studio' && (
              <HistoricalReplayScreen
                selectedStormName={selectedStormName}
                onSelectStorm={(name) => setSelectedStormName(name)}
                onSwitchTo3D={() => setActiveTab('ocean-atlas-3d')}
              />
            )}

            {normalizedTab === 'satellite-laboratory' && (
              <SatelliteScreen
                storms={storms}
                selectedStormName={selectedStormName}
                onSelectStorm={(name) => setSelectedStormName(name)}
                satelliteCrops={satelliteCrops}
              />
            )}

            {normalizedTab === 'model-observatory' && (
              <AIModelLabScreen />
            )}

            {normalizedTab === 'cyclone-explorer' && (
              <DatasetExplorerScreen
                onSelectStormAndLaunch={(name: string, tab: string) => {
                  setSelectedStormName(name);
                  setActiveTab(tab as ActiveTab);
                }}
              />
            )}

            {normalizedTab === 'scientific-evidence' && <MethodologyScreen />}
              {normalizedTab === 'data-module' && <DataModuleScreen />}
          </main>
        </div>
      </ReplayProvider>
    </div>
  );
};

export default App;
