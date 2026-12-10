import React from 'react';
import type { StormProfile } from '../types';
import type { ActiveTab } from './AppNavigation';
import { StormPicker } from './StormPicker';

interface AppHeaderProps {
  storms: StormProfile[];
  selectedStormName: string;
  onSelectStorm: (name: string) => void;
  systemConnected: boolean;
  hasSatelliteCrop: boolean;
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
}

export const AppHeader: React.FC<AppHeaderProps> = ({
  storms,
  selectedStormName,
  onSelectStorm,
  systemConnected,
  hasSatelliteCrop,
  activeTab,
  onSelectTab,
}) => {
  // Primary Atmospheric Atlas navigation tabs
  const navTabs: { id: ActiveTab; label: string }[] = [
    { id: 'atlas', label: 'Atlas' },
    { id: 'ocean-atlas-3d', label: 'Ocean Atlas (3D)' },
    { id: 'trajectory-studio', label: 'Trajectory Studio' },
    { id: 'satellite-laboratory', label: 'Satellite Laboratory' },
    { id: 'model-observatory', label: 'Model Observatory' },
    { id: 'cyclone-explorer', label: 'Cyclone Explorer' },
    { id: 'scientific-evidence', label: 'Scientific Evidence' },
    { id: 'data-module', label: 'Data Module' },
  ];

  const isTabActive = (tabId: ActiveTab) => {
    if (activeTab === tabId) return true;
    if (tabId === 'ocean-atlas-3d' && (activeTab === 'ocean-atlas-3d' || activeTab === '3d-earth')) return true;
    if (tabId === 'trajectory-studio' && activeTab === 'replay') return true;
    if (tabId === 'satellite-laboratory' && activeTab === 'satellite') return true;
    if (tabId === 'model-observatory' && (activeTab === 'lab' || activeTab === 'forecast')) return true;
    if (tabId === 'cyclone-explorer' && (activeTab === 'dataset' || activeTab === 'overview')) return true;
    if (tabId === 'scientific-evidence' && activeTab === 'methodology') return true;
    return false;
  };

  return (
    <header className="w-full bg-surface border-b border-outline-variant px-margin py-2.5 flex flex-wrap items-center justify-between sticky top-0 z-50 select-none shadow-xs">
      {/* Brand & Editorial Identity */}
      <div className="flex items-center gap-space-lg">
        <div
          onClick={() => onSelectTab('atlas')}
          className="flex items-center gap-space-sm cursor-pointer group"
        >
          <div className="w-6 h-6 flex items-center justify-center">
            <svg className="w-5 h-5 text-primary stroke-current fill-none stroke-[1.5]" viewBox="0 0 24 24">
              <circle cx="12" cy="12" r="9" strokeDasharray="2 2" className="animate-spin-slow" />
              <circle cx="12" cy="12" r="5.5" />
              <circle cx="12" cy="12" fill="currentColor" r="2" />
            </svg>
          </div>
          <span className="font-label-caps text-label-caps text-primary font-bold tracking-[0.2em] text-sm group-hover:text-secondary transition-colors">
            VAYUMARG
          </span>
        </div>

        <div className="hidden xl:flex items-center gap-space-xs text-on-surface-variant font-mono-sm text-mono-sm">
          <span className="text-outline-variant">//</span>
          <span className="tracking-wider">ATMOSPHERIC ATLAS</span>
          <span className="text-outline-variant">::</span>
          <span className="text-secondary font-semibold">N. INDIAN OCEAN BASIN</span>
        </div>
      </div>

      {/* Central Editorial Monospace Navigation Bar */}
      <nav className="flex items-center gap-1 overflow-x-auto py-1">
        {navTabs.map((tab) => {
          const active = isTabActive(tab.id);
          return (
            <button
              key={tab.id}
              onClick={() => onSelectTab(tab.id)}
              className={`px-3 py-1.5 font-label-caps text-label-caps transition-all cursor-pointer whitespace-nowrap ${
                active
                  ? 'bg-primary text-on-primary font-bold shadow-xs'
                  : 'text-on-surface-variant hover:text-primary hover:bg-surface-container'
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Right Flank: Cyclone Selector & Telemetry Status */}
      <div className="flex items-center gap-space-sm">
        {/* Authoritative Selected Cyclone Dropdown */}
        <div className="relative">
          <StormPicker storms={storms} selectedStormName={selectedStormName} onSelectStorm={onSelectStorm} />
        </div>

        {/* Telemetry Source Badge */}
        <div className="hidden lg:flex items-center gap-1 px-2 py-1 bg-surface-container border border-outline-variant font-mono-sm text-mono-sm text-on-surface-variant">
          <span className="font-bold text-primary">IBTrACS</span>
          <span>+</span>
          <span className="text-secondary font-bold">MOSDAC</span>
          {hasSatelliteCrop && (
            <span className="ml-1 text-[9px] px-1 bg-secondary-container text-primary font-bold">
              INSAT
            </span>
          )}
        </div>

        {/* Backend Connectivity Status Dot */}
        <div
          title={systemConnected ? 'Backend Operational (FastAPI + DB)' : 'Backend Disconnected'}
          className="flex items-center gap-1.5 px-2 py-1 bg-surface-container border border-outline-variant font-mono-sm text-mono-sm"
        >
          <span
            className={`w-2 h-2 rounded-full ${
              systemConnected ? 'bg-emerald-500 animate-pulse' : 'bg-[#E05A47]'
            }`}
          />
          <span className="text-primary font-bold hidden sm:inline text-[10px]">
            {systemConnected ? 'LINKED' : 'OFFLINE'}
          </span>
        </div>
      </div>
    </header>
  );
};
