import React from 'react';
import {
  Compass,
  MapPin,
  Satellite,
  Activity,
  Layers,
  BookOpen,
  Database,
} from 'lucide-react';

export type ActiveTab =
  | 'atlas'
  | 'ocean-atlas-3d'
  | '3d-earth'
  | 'trajectory-studio'
  | 'satellite-laboratory'
  | 'model-observatory'
  | 'cyclone-explorer'
  | 'scientific-evidence'
  | 'data-module'
  | 'replay'
  | 'overview'
  | 'satellite'
  | 'dataset'
  | 'forecast'
  | 'lab'
  | 'methodology';

interface AppNavigationProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  hasSatelliteCrop: boolean;
}

export const AppNavigation: React.FC<AppNavigationProps> = ({
  activeTab,
  onSelectTab,
}) => {
  const navItems: { id: ActiveTab; label: string; icon: React.FC<{ className?: string }>; badge?: string }[] = [
    {
      id: 'atlas',
      label: 'Atlas',
      icon: Compass,
      badge: 'MONOGRAPH',
    },
    {
      id: 'trajectory-studio',
      label: 'Trajectory Studio',
      icon: MapPin,
      badge: 'GATE G2.3',
    },
    {
      id: 'satellite-laboratory',
      label: 'Satellite Lab',
      icon: Satellite,
      badge: 'MOD A',
    },
    {
      id: 'model-observatory',
      label: 'Model Observatory',
      icon: Activity,
      badge: 'MOD B',
    },
    {
      id: 'cyclone-explorer',
      label: 'Cyclone Explorer',
      icon: Layers,
      badge: 'NIO CATALOG',
    },
    {
      id: 'scientific-evidence',
      label: 'Scientific Evidence',
      icon: BookOpen,
      badge: 'T ≤ T₀',
    },
    {
      id: 'data-module',
      label: 'Data Module',
      icon: Database,
      badge: 'DATASET',
    },
  ];

  const isTabActive = (tabId: ActiveTab) => {
    if (activeTab === tabId) return true;
    if (tabId === 'trajectory-studio' && activeTab === 'replay') return true;
    if (tabId === 'satellite-laboratory' && activeTab === 'satellite') return true;
    if (tabId === 'model-observatory' && (activeTab === 'lab' || activeTab === 'forecast')) return true;
    if (tabId === 'cyclone-explorer' && (activeTab === 'dataset' || activeTab === 'overview')) return true;
    if (tabId === 'scientific-evidence' && activeTab === 'methodology') return true;
    return false;
  };

  return (
    <aside className="w-14 hover:w-56 group bg-surface-container-low border-r border-outline-variant flex flex-col justify-between py-3 select-none shrink-0 transition-all duration-200 z-40 overflow-hidden shadow-xs">
      <div className="space-y-1 px-1.5">
        <div className="px-2.5 pb-2 text-[10px] font-mono font-bold text-on-surface-variant uppercase tracking-wider hidden group-hover:block whitespace-nowrap">
          Atmospheric Atlas
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = isTabActive(item.id);
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              title={item.label}
              className={`w-full flex items-center justify-between px-2.5 py-2 rounded text-xs font-mono transition-all cursor-pointer ${
                isActive
                  ? 'bg-primary text-on-primary font-bold shadow-xs'
                  : 'text-on-surface-variant hover:text-primary hover:bg-surface-container'
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <Icon
                  className={`w-4 h-4 shrink-0 ${
                    isActive ? 'text-secondary-fixed' : 'text-on-surface-variant'
                  }`}
                />
                <span className="hidden group-hover:inline truncate font-mono text-[11px]">
                  {item.label}
                </span>
              </div>
              {item.badge && (
                <span
                  className={`hidden group-hover:inline px-1 py-0.2 text-[8px] font-mono shrink-0 ${
                    isActive
                      ? 'bg-secondary text-on-secondary'
                      : 'bg-surface-container-high text-on-surface-variant'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Footer info in drawer */}
      <div className="px-2 pt-2 border-t border-outline-variant/60 hidden group-hover:block text-[9px] font-mono text-on-surface-variant">
        <div>VAYUMARG 3.0</div>
        <div className="text-[8px] text-secondary">NIO Basin 1982-2024</div>
      </div>
    </aside>
  );
};
