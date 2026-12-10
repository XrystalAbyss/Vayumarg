import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import type {
  ObservationPoint,
  ForecastPoint,
  HindsightVerificationPoint,
  ModelTrajectoryData,
  LandfallCandidate,
} from '../types';
import { Layers, ShieldCheck, KeyRound, Maximize2, Compass } from 'lucide-react';
import { NIO_BASEMAP_GEOJSON } from '../data/nioBasemap';

interface TrackMapProps {
  observations: ObservationPoint[];
  selectedObservation?: ObservationPoint | null;
  onSelectObservation?: (obs: ObservationPoint) => void;
  forecastPoints?: ForecastPoint[] | null;
  verificationPoints?: HindsightVerificationPoint[] | null;
  showVerification?: boolean;
  className?: string;
  modelTrajectories?: Record<string, ModelTrajectoryData> | null;
  activeModelId?: string;
  visibleModelIds?: string[];
  landfallCandidate?: LandfallCandidate | null;
  horizonFilter?: number | 'ALL';
  viewMode?: 'focus' | 'overview';
  onToggleViewMode?: () => void;
}

// Major geographic labels across the North Indian Ocean basin
const BASIN_LABELS = [
  { name: 'ARABIAN SEA', lat: 16.5, lon: 65.0, cls: 'text-xs tracking-[0.25em] text-[#3F556D] font-bold' },
  { name: 'BAY OF BENGAL', lat: 14.5, lon: 88.5, cls: 'text-xs tracking-[0.25em] text-[#3F556D] font-bold' },
  { name: 'INDIAN OCEAN', lat: 2.0, lon: 76.0, cls: 'text-[11px] tracking-[0.3em] text-[#2F445B] font-semibold' },
  { name: 'INDIA', lat: 22.0, lon: 78.5, cls: 'text-[11px] tracking-wider text-[#4E6782] font-semibold' },
  { name: 'SRI LANKA', lat: 7.5, lon: 80.8, cls: 'text-[9px] tracking-wider text-[#4E6782]' },
  { name: 'PAKISTAN', lat: 28.5, lon: 66.5, cls: 'text-[10px] tracking-wider text-[#4E6782]' },
  { name: 'OMAN', lat: 21.5, lon: 56.5, cls: 'text-[10px] tracking-wider text-[#4E6782]' },
  { name: 'BANGLADESH', lat: 24.0, lon: 90.2, cls: 'text-[9px] tracking-wider text-[#4E6782]' },
  { name: 'MYANMAR', lat: 19.5, lon: 96.0, cls: 'text-[10px] tracking-wider text-[#4E6782]' },
];

export const TrackMap: React.FC<TrackMapProps> = ({
  observations,
  selectedObservation,
  onSelectObservation,
  forecastPoints,
  verificationPoints,
  showVerification = false,
  className = '',
  modelTrajectories,
  activeModelId = 'constant_velocity_geodesic',
  visibleModelIds,
  landfallCandidate,
  horizonFilter = 'ALL',
  viewMode = 'focus',
  onToggleViewMode,
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const basemapGroupRef = useRef<L.LayerGroup | null>(null);
  const trackGroupRef = useRef<L.LayerGroup | null>(null);
  const onlineTileLayerRef = useRef<L.TileLayer | null>(null);

  // View mode management: 'focus' (forecast & crossing) vs 'overview' (basin extent)
  const [internalViewMode, setInternalViewMode] = useState<'focus' | 'overview'>('focus');
  const currentViewMode = viewMode ?? internalViewMode;

  const handleToggleViewMode = () => {
    if (onToggleViewMode) {
      onToggleViewMode();
    } else {
      setInternalViewMode((prev) => (prev === 'focus' ? 'overview' : 'focus'));
    }
  };

  // Default mode is strictly keyless offline vector basemap
  const [useOnlineCarto, setUseOnlineCarto] = useState<boolean>(false);
  const [cartoApiKey, setCartoApiKey] = useState<string>(() => localStorage.getItem('carto_api_key') || '');
  const [showKeyModal, setShowKeyModal] = useState<boolean>(false);
  const [keyInput, setKeyInput] = useState<string>('');

  // 1. Initialize Leaflet map and local keyless offline basemap
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    // Center on Bay of Bengal / Arabian Sea (16°N, 76°E)
    const map = L.map(mapContainerRef.current, {
      center: [16.0, 76.0],
      zoom: 5,
      minZoom: 3,
      maxZoom: 11,
      zoomControl: false,
      attributionControl: false,
    });

    // Zoom control in top right
    L.control.zoom({ position: 'topright' }).addTo(map);

    // Metric scale control in bottom right
    L.control.scale({ imperial: false, metric: true, position: 'bottomright' }).addTo(map);

    // Base layer group (Ocean, Land polygons, Graticule, Basin labels)
    const basemapGroup = L.layerGroup().addTo(map);
    basemapGroupRef.current = basemapGroup;

    // Render local authentic Natural Earth GeoJSON land polygons
    L.geoJSON(NIO_BASEMAP_GEOJSON as any, {
      style: {
        fillColor: '#1B2B3A', // Land polygon fill
        fillOpacity: 1.0,
        color: '#526A7D',     // Coastline and national boundary stroke
        weight: 1.2,
        opacity: 0.9,
      },
      interactive: false,
    }).addTo(basemapGroup);

    // 5-degree Lat/Lon Graticule lines (Meteorological coordinate grid)
    for (let lat = 5; lat <= 35; lat += 5) {
      L.polyline([[lat, 40], [lat, 105]], {
        color: '#27394B',
        weight: 0.75,
        dashArray: '3, 4',
        opacity: 0.8,
        interactive: false,
      }).addTo(basemapGroup);

      // Edge latitude tick label
      L.marker([lat, 41], {
        icon: L.divIcon({
          className: 'pointer-events-none select-none',
          html: `<div class="text-[9px] font-mono text-[#3F556D] -mt-2">${lat}°N</div>`,
        }),
      }).addTo(basemapGroup);
    }

    for (let lon = 45; lon <= 105; lon += 10) {
      L.polyline([[0, lon], [38, lon]], {
        color: '#27394B',
        weight: 0.75,
        dashArray: '3, 4',
        opacity: 0.8,
        interactive: false,
      }).addTo(basemapGroup);

      // Edge longitude tick label
      L.marker([1, lon], {
        icon: L.divIcon({
          className: 'pointer-events-none select-none',
          html: `<div class="text-[9px] font-mono text-[#3F556D] -ml-3">${lon}°E</div>`,
        }),
      }).addTo(basemapGroup);
    }

    // Add static geographic labels
    BASIN_LABELS.forEach((lbl) => {
      L.marker([lbl.lat, lbl.lon], {
        icon: L.divIcon({
          className: 'pointer-events-none select-none',
          html: `<div class="${lbl.cls} whitespace-nowrap">${lbl.name}</div>`,
        }),
      }).addTo(basemapGroup);
    });

    // Dynamic track group (Historical fixes, Forecast, Verification)
    const trackGroup = L.layerGroup().addTo(map);
    trackGroupRef.current = trackGroup;

    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // 2. Handle Optional Online CARTO Tile Layer (Strictly opt-in with valid API key)
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (onlineTileLayerRef.current) {
      map.removeLayer(onlineTileLayerRef.current);
      onlineTileLayerRef.current = null;
    }

    if (useOnlineCarto && cartoApiKey.trim()) {
      const tileUrl = `https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?api_key=${encodeURIComponent(
        cartoApiKey.trim()
      )}`;
      const layer = L.tileLayer(tileUrl, {
        subdomains: 'abcd',
        maxZoom: 18,
        attribution: '&copy; CARTO, &copy; OpenStreetMap',
      });

      layer.on('tileerror', () => {
        setUseOnlineCarto(false);
      });

      layer.addTo(map);
      layer.bringToBack();
      onlineTileLayerRef.current = layer;
    }
  }, [useOnlineCarto, cartoApiKey]);

  // 3. Render Historical Track, Continuous Trajectories, Forecasts, and Landfall
  useEffect(() => {
    const map = mapInstanceRef.current;
    const group = trackGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();

    if (!observations || observations.length === 0) return;

    const latLngs: L.LatLngTuple[] = observations.map((o) => [o.latitude, o.longitude]);

    // 3a. Draw Continuous Historical Track Line (Atmospheric Atlas Warm Ivory #FAF9F4)
    L.polyline(latLngs, {
      color: '#FAF9F4',
      weight: 2.5,
      opacity: 0.95,
      smoothFactor: 1.0,
    }).addTo(group);

    // Identify start, end, and selected indices
    const startIndex = 0;
    const endIndex = observations.length - 1;
    const selectedTime = selectedObservation?.iso_time || selectedObservation?.observation_time_utc;
    const selectedIndex = selectedTime
      ? observations.findIndex((o) => (o.iso_time || o.observation_time_utc) === selectedTime)
      : -1;

    // 3b. Draw Observation Markers with Intelligent De-cluttering
    observations.forEach((obs, idx) => {
      const obsTime = (obs.iso_time || obs.observation_time_utc || '').replace('T', ' ').substring(0, 16);
      const isStart = idx === startIndex;
      const isEnd = idx === endIndex;
      const isSelected = idx === selectedIndex;
      const windKt = obs.wind_speed_knots || 0;

      let catColor = '#65C4D6'; // D / DD
      if (windKt >= 34) catColor = '#38BDF8'; // CS / SCS
      if (windKt >= 64) catColor = '#E6AB65'; // VSCS
      if (windKt >= 90) catColor = '#D86F6F'; // ESCS / SuCS

      if (isStart) {
        const startMarker = L.circleMarker([obs.latitude, obs.longitude], {
          radius: isSelected ? 8 : 6,
          fillColor: '#10B981',
          color: isSelected ? '#F5F7FA' : '#0B1624',
          weight: isSelected ? 3 : 2,
          fillOpacity: 1.0,
        });

        startMarker.bindTooltip(
          `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#10B981]/60 font-sans">
            <div class="font-bold text-[#10B981] flex items-center gap-1">● GENESIS / START (Fix #1)</div>
            <div class="text-[#96A8BB] font-mono">${obsTime} UTC</div>
            <div class="text-[#EDF3F9] font-medium">${obs.imd_category || 'Initial Fix'} • ${obs.latitude.toFixed(2)}°N, ${obs.longitude.toFixed(2)}°E</div>
            <div class="text-[#96A8BB] font-mono mt-0.5">Wind: ${obs.wind_speed_knots ?? '-'} kt | Pres: ${obs.central_pressure_hpa ?? '-'} hPa</div>
          </div>`,
          { direction: 'top', offset: [0, -6], className: 'map-tooltip' }
        );

        if (onSelectObservation) startMarker.on('click', () => onSelectObservation(obs));
        startMarker.addTo(group);
        return;
      }

      if (isEnd && !isStart) {
        const endMarker = L.circleMarker([obs.latitude, obs.longitude], {
          radius: isSelected ? 8 : 6,
          fillColor: '#F43F5E',
          color: isSelected ? '#F5F7FA' : '#0B1624',
          weight: isSelected ? 3 : 2,
          fillOpacity: 1.0,
        });

        endMarker.bindTooltip(
          `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#F43F5E]/60 font-sans">
            <div class="font-bold text-[#F43F5E] flex items-center gap-1">■ LATEST / FINAL FIX (#${idx + 1})</div>
            <div class="text-[#96A8BB] font-mono">${obsTime} UTC</div>
            <div class="text-[#EDF3F9] font-medium">${obs.imd_category || 'Final Fix'} • ${obs.latitude.toFixed(2)}°N, ${obs.longitude.toFixed(2)}°E</div>
            <div class="text-[#96A8BB] font-mono mt-0.5">Wind: ${obs.wind_speed_knots ?? '-'} kt | Pres: ${obs.central_pressure_hpa ?? '-'} hPa</div>
          </div>`,
          { direction: 'top', offset: [0, -6], className: 'map-tooltip' }
        );

        if (onSelectObservation) endMarker.on('click', () => onSelectObservation(obs));
        endMarker.addTo(group);
        return;
      }

      if (isSelected) {
        const selMarker = L.circleMarker([obs.latitude, obs.longitude], {
          radius: 8,
          fillColor: '#F5F7FA',
          color: '#65C4D6',
          weight: 3.5,
          fillOpacity: 1.0,
        });

        selMarker.bindTooltip(
          `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#65C4D6] font-sans">
            <div class="font-bold text-[#65C4D6]">SELECTED OBSERVATION (Fix #${idx + 1})</div>
            <div class="text-[#96A8BB] font-mono">${obsTime} UTC</div>
            <div class="text-[#EDF3F9] font-medium">${obs.imd_category || 'Cyclonic Observation'} • ${obs.latitude.toFixed(2)}°N, ${obs.longitude.toFixed(2)}°E</div>
            <div class="text-[#96A8BB] font-mono mt-0.5">Wind: ${obs.wind_speed_knots ?? '-'} kt | Pres: ${obs.central_pressure_hpa ?? '-'} hPa</div>
          </div>`,
          { direction: 'top', offset: [0, -8], className: 'map-tooltip' }
        );

        if (onSelectObservation) selMarker.on('click', () => onSelectObservation(obs));
        selMarker.addTo(group);
        return;
      }

      const microMarker = L.circleMarker([obs.latitude, obs.longitude], {
        radius: 2.5,
        fillColor: catColor,
        color: catColor,
        weight: 0,
        fillOpacity: 0.8,
      });

      microMarker.bindTooltip(
        `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#1E2E42] font-sans shadow-lg">
          <div class="font-bold text-[#65C4D6]">Fix #${idx + 1} • ${obsTime} UTC</div>
          <div class="text-[#EDF3F9] font-medium">${obs.imd_category || 'Observation'} • ${obs.latitude.toFixed(2)}°N, ${obs.longitude.toFixed(2)}°E</div>
          <div class="text-[#96A8BB] font-mono mt-0.5">Wind: ${obs.wind_speed_knots ?? '-'} kt | Pres: ${obs.central_pressure_hpa ?? '-'} hPa</div>
        </div>`,
        { direction: 'top', offset: [0, -4], className: 'map-tooltip' }
      );

      microMarker.on('mouseover', () => {
        microMarker.setRadius(5.5);
        microMarker.setStyle({ weight: 2, color: '#F5F7FA' });
      });

      microMarker.on('mouseout', () => {
        microMarker.setRadius(2.5);
        microMarker.setStyle({ weight: 0, color: catColor });
      });

      if (onSelectObservation) {
        microMarker.on('click', () => onSelectObservation(obs));
      }

      microMarker.addTo(group);
    });

    // 3c. Draw Multi-Model Trajectories or Fallback Forecast
    const modelsToDraw = modelTrajectories
      ? Object.entries(modelTrajectories).filter(
          ([mId]) => !visibleModelIds || visibleModelIds.includes(mId)
        )
      : [];

    if (modelsToDraw.length > 0) {
      // Sort so non-primary models are drawn first, primary model drawn on top
      modelsToDraw.sort(([aId], [bId]) => {
        if (aId === activeModelId) return 1;
        if (bId === activeModelId) return -1;
        return 0;
      });

      modelsToDraw.forEach(([mId, mData]) => {
        const isPrimary = mId === activeModelId;
        const color = mData.color || '#E6AB65';
        const trajPoints = mData.continuous_trajectory || [];

        // Continuous geodesic line
        if (trajPoints.length > 1) {
          const lineLatLngs: L.LatLngTuple[] = trajPoints.map((pt) => [pt.latitude, pt.longitude]);
          let dashArray: string | undefined = undefined;
          let weight = isPrimary ? 3.5 : 2.5;
          let opacity = isPrimary ? 0.95 : 0.8;

          if (mId === 'learned_track_gru') {
            dashArray = '6, 6';
            weight = isPrimary ? 3.5 : 2.5;
          } else if (mId === 'hybrid_residual') {
            dashArray = '8, 4, 2, 4';
            weight = isPrimary ? 3.5 : 2.5;
          } else if (mId === 'persistence_stationary') {
            dashArray = '2, 5';
            weight = 2.5;
            opacity = 0.7;
          } else if (mId === 'constant_velocity_geodesic') {
            dashArray = undefined; // solid
            weight = isPrimary ? 3.5 : 2.5;
          }

          L.polyline(lineLatLngs, {
            color,
            weight,
            dashArray,
            opacity,
          }).addTo(group);
        }

        // Forecast endpoint markers (+6h, +12h, +24h)
        const endpoints = (mData.forecast_points || []).filter(
          (f) => horizonFilter === 'ALL' || f.lead_time_hours === horizonFilter
        );

        endpoints.forEach((f) => {
          // Empirical uncertainty radius circle (shown for primary model or single filter)
          if (isPrimary && f.uncertainty_radius_km) {
            L.circle([f.predicted_latitude, f.predicted_longitude], {
              radius: f.uncertainty_radius_km * 1000,
              color,
              weight: 1,
              opacity: 0.45,
              fillColor: color,
              fillOpacity: 0.08,
              dashArray: '3, 4',
            }).addTo(group);
          }

          const fMarker = L.circleMarker([f.predicted_latitude, f.predicted_longitude], {
            radius: isPrimary ? 6.5 : 4.5,
            fillColor: color,
            color: '#0B1624',
            weight: isPrimary ? 2 : 1.5,
            fillOpacity: 1.0,
          });

          const validTime = (f.valid_time_utc || '').replace('T', ' ').substring(0, 16);
          fMarker.bindTooltip(
            `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[${color}] font-sans shadow-xl">
              <div class="font-bold flex items-center justify-between gap-2" style="color: ${color}">
                <span>+${f.lead_time_hours}h Forecast</span>
                <span class="text-[9px] font-mono px-1 rounded bg-[#172333]">${mData.model_name}</span>
              </div>
              <div class="text-[#96A8BB] font-mono">${validTime} UTC</div>
              <div class="text-[#EDF3F9] font-medium">${(f.predicted_imd_category === 'NOT_COMPARABLE' || f.predicted_imd_category === 'UNVERIFIED_WIND_CONVENTION') ? 'Category: NOT_COMPARABLE' : (f.predicted_imd_category || 'Forecast Fix')} • ${f.predicted_latitude.toFixed(2)}°N, ${f.predicted_longitude.toFixed(2)}°E</div>
              <div class="text-[#EDF3F9] font-mono mt-0.5">Wind: ${f.predicted_wind_knots} kt | Illustrative Radius (Unvalidated): ±${f.uncertainty_radius_km || 0} km</div>
              <div class="text-[9px] text-[#96A8BB] italic mt-0.5">Status: ${f.epistemic_status}</div>
            </div>`,
            { direction: 'top', offset: [0, -8], className: 'map-tooltip' }
          );

          fMarker.addTo(group);
        });
      });
    } else if (forecastPoints && forecastPoints.length > 0) {
      // Fallback single forecast rendering
      const lastObs = observations[observations.length - 1];
      const filteredForecast = forecastPoints.filter(
        (f) => horizonFilter === 'ALL' || f.lead_time_hours === horizonFilter
      );
      const forecastLatLngs: L.LatLngTuple[] = [
        [lastObs.latitude, lastObs.longitude],
        ...filteredForecast.map((f) => [f.predicted_latitude, f.predicted_longitude] as L.LatLngTuple),
      ];

      L.polyline(forecastLatLngs, {
        color: '#E6AB65',
        weight: 3,
        dashArray: '5, 7',
        opacity: 0.95,
      }).addTo(group);

      filteredForecast.forEach((f) => {
        L.circle([f.predicted_latitude, f.predicted_longitude], {
          radius: f.uncertainty_radius_km * 1000,
          color: '#E6AB65',
          weight: 1,
          opacity: 0.45,
          fillColor: '#E6AB65',
          fillOpacity: 0.08,
          dashArray: '3, 4',
        }).addTo(group);

        const fMarker = L.circleMarker([f.predicted_latitude, f.predicted_longitude], {
          radius: 6.5,
          fillColor: '#E6AB65',
          color: '#0B1624',
          weight: 2,
          fillOpacity: 1.0,
        });

        const validTime = (f.valid_time_utc || '').replace('T', ' ').substring(0, 16);
        fMarker.bindTooltip(
          `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#E6AB65] font-sans">
            <div class="font-bold text-[#E6AB65]">+${f.lead_time_hours}h Forecast Horizon</div>
            <div class="text-[#96A8BB] font-mono">${validTime} UTC</div>
            <div class="text-[#EDF3F9] font-medium">${(f.predicted_imd_category === 'NOT_COMPARABLE' || f.predicted_imd_category === 'UNVERIFIED_WIND_CONVENTION') ? 'Category: NOT_COMPARABLE' : (f.predicted_imd_category || 'Forecast Fix')} • ${f.predicted_latitude.toFixed(2)}°N, ${f.predicted_longitude.toFixed(2)}°E</div>
            <div class="text-[#EDF3F9] font-mono mt-0.5">Est. Wind: ${f.predicted_wind_speed_knots} kt | Illustrative Radius (Unvalidated): ±${f.uncertainty_radius_km} km</div>
          </div>`,
          { direction: 'top', offset: [0, -8], className: 'map-tooltip' }
        );

        fMarker.addTo(group);
      });
    }

    // 3d. Draw Landfall Crossing Marker (Flashing Coral Target)
    if (landfallCandidate && landfallCandidate.has_crossing && landfallCandidate.crossing_latitude != null && landfallCandidate.crossing_longitude != null) {
      // Outer pulsing ring
      L.circleMarker([landfallCandidate.crossing_latitude, landfallCandidate.crossing_longitude], {
        radius: 12,
        fillColor: '#F43F5E',
        color: '#F43F5E',
        weight: 1.5,
        fillOpacity: 0.25,
        dashArray: '3, 3',
      }).addTo(group);

      // Inner target core
      const landfallMarker = L.circleMarker(
        [landfallCandidate.crossing_latitude, landfallCandidate.crossing_longitude],
        {
          radius: 7,
          fillColor: '#F43F5E',
          color: '#FFFFFF',
          weight: 2.5,
          fillOpacity: 1.0,
        }
      );

      const crossTime = (landfallCandidate.estimated_crossing_time_utc || '').replace('T', ' ').substring(0, 16);
      landfallMarker.bindTooltip(
        `<div class="p-2 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#F43F5E] font-sans shadow-2xl max-w-xs">
          <div class="font-bold text-[#F43F5E] flex items-center gap-1.5 uppercase tracking-wider text-[11px]">
            <span>⚠ PROJECTED COASTLINE CROSSING</span>
          </div>
          <div class="text-[#EDF3F9] font-semibold text-sm pt-0.5">
            ${landfallCandidate.intercepted_territory || 'Coastal Sector'}
          </div>
          <div class="text-[#96A8BB] font-mono text-[11px] mt-0.5">
            Est. Time: ${crossTime} UTC (+${landfallCandidate.lead_time_hours}h)
          </div>
          <div class="text-[#CCD7E2] font-mono text-[11px]">
            Coordinates: ${landfallCandidate.crossing_latitude.toFixed(2)}°N, ${landfallCandidate.crossing_longitude.toFixed(2)}°E
          </div>
          <div class="text-[9px] text-[#D86F6F] italic pt-1 border-t border-[#1E2E42] mt-1 leading-tight">
            ${landfallCandidate.disclaimer}
          </div>
        </div>`,
        { direction: 'top', offset: [0, -10], className: 'map-tooltip' }
      );

      landfallMarker.addTo(group);
    }

    // 3e. Draw Retrospective Hindsight Verification Points (Pale Gray #CCD7E2)
    if (showVerification && verificationPoints && verificationPoints.length > 0) {
      verificationPoints.forEach((v) => {
        if (v.actual_latitude != null && v.actual_longitude != null) {
          if (v.predicted_latitude != null && v.predicted_longitude != null) {
            L.polyline(
              [
                [v.predicted_latitude, v.predicted_longitude],
                [v.actual_latitude, v.actual_longitude],
              ],
              {
                color: '#96A8BB',
                weight: 1.5,
                dashArray: '2, 3',
                opacity: 0.75,
              }
            ).addTo(group);
          }

          const vMarker = L.circleMarker([v.actual_latitude, v.actual_longitude], {
            radius: 5.5,
            fillColor: '#CCD7E2',
            color: '#111B28',
            weight: 2,
            fillOpacity: 0.95,
          });

          const vTime = (v.valid_time_utc || '').replace('T', ' ').substring(0, 16);
          vMarker.bindTooltip(
            `<div class="p-1.5 text-xs bg-[#111B28] text-[#EDF3F9] rounded border border-[#CCD7E2] font-sans shadow-lg">
              <div class="font-bold text-[#CCD7E2]">+${v.lead_time_hours}h Ground-Truth Fix</div>
              <div class="text-[#96A8BB] font-mono">${vTime} UTC</div>
              <div class="text-[#EDF3F9] font-medium">${v.actual_category || 'Verified Fix'} • ${v.actual_latitude.toFixed(2)}°N, ${v.actual_longitude.toFixed(2)}°E</div>
              <div class="text-[#EDF3F9] font-mono mt-0.5">Actual Wind: ${v.actual_wind_kt ?? '-'} kt</div>
              <div class="text-[#E6AB65] font-mono font-bold mt-0.5">Track Error: ${v.track_error_km?.toFixed(1) ?? '-'} km</div>
            </div>`,
            { direction: 'top', offset: [0, -6], className: 'map-tooltip' }
          );

          vMarker.addTo(group);
        }
      });
    }

    // 3f. Smoothly Fit Map Bounds according to active viewMode (Focus vs Regional Overview)
    if (latLngs.length > 0) {
      if (currentViewMode === 'overview') {
        map.setView([16.0, 76.0], 5);
      } else {
        // Focus mode: fit issuance fix, active forecast endpoints, and coastline crossing
        const lastObs = selectedObservation || observations[observations.length - 1];
        let minLat = lastObs.latitude;
        let maxLat = lastObs.latitude;
        let minLon = lastObs.longitude;
        let maxLon = lastObs.longitude;

        if (modelsToDraw.length > 0) {
          modelsToDraw.forEach(([, m]) => {
            (m.forecast_points || []).forEach((f) => {
              minLat = Math.min(minLat, f.predicted_latitude);
              maxLat = Math.max(maxLat, f.predicted_latitude);
              minLon = Math.min(minLon, f.predicted_longitude);
              maxLon = Math.max(maxLon, f.predicted_longitude);
            });
          });
        } else if (forecastPoints) {
          forecastPoints.forEach((f) => {
            minLat = Math.min(minLat, f.predicted_latitude);
            maxLat = Math.max(maxLat, f.predicted_latitude);
            minLon = Math.min(minLon, f.predicted_longitude);
            maxLon = Math.max(maxLon, f.predicted_longitude);
          });
        }

        if (
          landfallCandidate &&
          landfallCandidate.has_crossing &&
          landfallCandidate.crossing_latitude != null &&
          landfallCandidate.crossing_longitude != null
        ) {
          minLat = Math.min(minLat, landfallCandidate.crossing_latitude);
          maxLat = Math.max(maxLat, landfallCandidate.crossing_latitude);
          minLon = Math.min(minLon, landfallCandidate.crossing_longitude);
          maxLon = Math.max(maxLon, landfallCandidate.crossing_longitude);
        }

        // Prevent over-zooming on stationary storms by enforcing a minimum span of 3.5 degrees
        const latSpan = maxLat - minLat;
        const lonSpan = maxLon - minLon;
        const MIN_SPAN = 3.5;
        if (latSpan < MIN_SPAN) {
          const pad = (MIN_SPAN - latSpan) / 2;
          minLat -= pad;
          maxLat += pad;
        }
        if (lonSpan < MIN_SPAN) {
          const pad = (MIN_SPAN - lonSpan) / 2;
          minLon -= pad;
          maxLon += pad;
        }

        map.fitBounds(
          L.latLngBounds([
            [minLat, minLon],
            [maxLat, maxLon],
          ]),
          { padding: [50, 50], maxZoom: 8 }
        );
      }
    }
  }, [
    observations,
    selectedObservation,
    forecastPoints,
    verificationPoints,
    showVerification,
    onSelectObservation,
    modelTrajectories,
    activeModelId,
    visibleModelIds,
    landfallCandidate,
    horizonFilter,
    currentViewMode,
  ]);

  const handleResetBounds = () => {
    const map = mapInstanceRef.current;
    if (!map || !observations || observations.length === 0) return;
    if (currentViewMode === 'overview') {
      map.setView([16.0, 76.0], 5);
      return;
    }
    const lastObs = selectedObservation || observations[observations.length - 1];
    let minLat = lastObs.latitude;
    let maxLat = lastObs.latitude;
    let minLon = lastObs.longitude;
    let maxLon = lastObs.longitude;

    if (modelTrajectories) {
      Object.values(modelTrajectories).forEach((m) => {
        (m.forecast_points || []).forEach((f) => {
          minLat = Math.min(minLat, f.predicted_latitude);
          maxLat = Math.max(maxLat, f.predicted_latitude);
          minLon = Math.min(minLon, f.predicted_longitude);
          maxLon = Math.max(maxLon, f.predicted_longitude);
        });
      });
    } else if (forecastPoints) {
      forecastPoints.forEach((f) => {
        minLat = Math.min(minLat, f.predicted_latitude);
        maxLat = Math.max(maxLat, f.predicted_latitude);
        minLon = Math.min(minLon, f.predicted_longitude);
        maxLon = Math.max(maxLon, f.predicted_longitude);
      });
    }

    const latSpan = maxLat - minLat;
    const lonSpan = maxLon - minLon;
    const MIN_SPAN = 3.5;
    if (latSpan < MIN_SPAN) {
      const pad = (MIN_SPAN - latSpan) / 2;
      minLat -= pad;
      maxLat += pad;
    }
    if (lonSpan < MIN_SPAN) {
      const pad = (MIN_SPAN - lonSpan) / 2;
      minLon -= pad;
      maxLon += pad;
    }

    map.fitBounds(
      L.latLngBounds([
        [minLat, minLon],
        [maxLat, maxLon],
      ]),
      { padding: [50, 50], maxZoom: 8 }
    );
  };

  const handleSaveApiKey = () => {
    localStorage.setItem('carto_api_key', keyInput.trim());
    setCartoApiKey(keyInput.trim());
    setShowKeyModal(false);
    if (keyInput.trim()) {
      setUseOnlineCarto(true);
    } else {
      setUseOnlineCarto(false);
    }
  };

  return (
    <div className={`relative w-full h-full min-h-[420px] rounded-md border border-[#1E2E42] bg-[#0B1624] overflow-hidden ${className}`}>
      {/* Map canvas container */}
      <div ref={mapContainerRef} className="w-full h-full min-h-[420px] bg-[#0B1624]" />

      {/* Top Header Mode Indicator & Quick Map Controls */}
      <div className="absolute top-3 right-12 z-20 flex items-center gap-2">
        {/* View Mode Toggle: Forecast Focus vs Regional Overview */}
        <button
          onClick={handleToggleViewMode}
          title={
            currentViewMode === 'focus'
              ? 'Switch to Regional Overview (North Indian Ocean Basin)'
              : 'Switch to Forecast Focus (Trajectory Zoom)'
          }
          className={`px-2.5 py-1 border rounded transition-colors cursor-pointer shadow-md flex items-center gap-1.5 text-xs font-semibold backdrop-blur-sm ${
            currentViewMode === 'focus'
              ? 'bg-[#172333]/95 border-[#61BACB]/60 text-[#61BACB]'
              : 'bg-[#172333]/95 border-[#1E2E42] text-[#96A8BB] hover:text-[#EDF3F9]'
          }`}
        >
          <Compass className="w-3.5 h-3.5 text-[#61BACB]" />
          <span className="text-[11px]">
            {currentViewMode === 'focus' ? 'Forecast Focus' : 'Regional Overview'}
          </span>
        </button>

        {/* Reset Extent Button */}
        <button
          onClick={handleResetBounds}
          title="Reset map view to active extents"
          className="p-1.5 bg-[#172333]/90 hover:bg-[#1D2B3D] border border-[#1E2E42] text-[#96A8BB] hover:text-[#EDF3F9] rounded transition-colors cursor-pointer shadow-md flex items-center gap-1 text-xs"
        >
          <Maximize2 className="w-3.5 h-3.5" />
          <span className="hidden sm:inline text-[11px]">Reset View</span>
        </button>

        {/* Offline Vector Basemap Badge */}
        <div className="bg-[#111B28]/95 border border-[#1E2E42] px-2.5 py-1 rounded text-xs text-[#96A8BB] flex items-center gap-1.5 shadow-md backdrop-blur-sm">
          <ShieldCheck className="w-3.5 h-3.5 text-[#10B981]" />
          <span>{useOnlineCarto ? 'CARTO Online (Auth)' : 'Keyless Offline Basemap (WGS84)'}</span>
        </div>

        {/* Optional Online CARTO Key Config Button */}
        <button
          onClick={() => {
            setKeyInput(cartoApiKey);
            setShowKeyModal(true);
          }}
          title="Configure optional CARTO API key"
          className="p-1.5 bg-[#172333]/90 hover:bg-[#1D2B3D] border border-[#1E2E42] text-[#96A8BB] hover:text-[#EDF3F9] rounded transition-colors cursor-pointer shadow-md"
        >
          <KeyRound className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Optional CARTO Key Modal */}
      {showKeyModal && (
        <div className="absolute inset-0 z-50 bg-[#0B111B]/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#111B28] border border-[#1E2E42] rounded-lg p-4 max-w-sm w-full shadow-2xl space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#EDF3F9] uppercase tracking-wider flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-[#65C4D6]" />
                Basemap Provider Settings
              </span>
              <button
                onClick={() => setShowKeyModal(false)}
                className="text-xs text-[#96A8BB] hover:text-[#EDF3F9]"
              >
                ✕
              </button>
            </div>
            <p className="text-[11px] text-[#96A8BB] leading-relaxed">
              Vayumarg operates by default with a 100% keyless, offline Natural Earth vector basemap. If you have an official CARTO API key, enter it below to enable optional dark raster tiles.
            </p>
            <div className="space-y-1">
              <label className="text-[10px] text-[#96A8BB] uppercase tracking-wider font-semibold">
                CARTO API Key (Optional)
              </label>
              <input
                type="password"
                value={keyInput}
                onChange={(e) => setKeyInput(e.target.value)}
                placeholder="Leave blank for offline vector basemap"
                className="w-full bg-[#0B1624] border border-[#1E2E42] rounded px-2.5 py-1.5 text-xs text-[#EDF3F9] font-mono focus:outline-none focus:border-[#65C4D6]"
              />
            </div>
            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                onClick={() => {
                  setKeyInput('');
                  localStorage.removeItem('carto_api_key');
                  setCartoApiKey('');
                  setUseOnlineCarto(false);
                  setShowKeyModal(false);
                }}
                className="px-2.5 py-1 text-xs text-[#D86F6F] hover:bg-[#1D2B3D] rounded border border-transparent hover:border-[#D86F6F]/40 cursor-pointer"
              >
                Reset to Offline
              </button>
              <button
                onClick={handleSaveApiKey}
                className="px-3 py-1 text-xs bg-[#1D2B3D] hover:bg-[#2B3D55] text-[#65C4D6] border border-[#65C4D6]/50 rounded cursor-pointer font-medium"
              >
                Save & Apply
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Trajectory Map Legend Overlay */}
      <div className="absolute bottom-3 left-3 z-20 bg-[#111B28]/95 border border-[#1E2E42] p-2.5 rounded-md text-xs backdrop-blur-sm shadow-lg max-w-[280px]">
        <div className="font-semibold text-[#EDF3F9] text-[11px] mb-1.5 uppercase tracking-wider flex items-center justify-between">
          <span>Projection Reference</span>
          <span className="text-[10px] text-[#96A8BB] font-mono">WGS 84</span>
        </div>
        <div className="space-y-1.5 text-[11px]">
          <div className="flex items-center gap-2">
            <span className="w-3 h-0.5 bg-[#65C4D6] rounded"></span>
            <span className="w-2 h-2 rounded-full bg-[#10B981] border border-[#F5F7FA]"></span>
            <span className="text-[#EDF3F9]">Observed Past Track</span>
          </div>

          {/* Model paths */}
          {modelTrajectories ? (
            <>
              {(!visibleModelIds || visibleModelIds.includes('constant_velocity_geodesic')) && (
                <div className="flex items-center gap-2">
                  <span className="w-3 h-0.5 bg-[#E6AB65]"></span>
                  <span className="text-[#E6AB65]">B1 Geodesic (Baseline)</span>
                </div>
              )}
              {(!visibleModelIds || visibleModelIds.includes('learned_track_gru')) && (
                <div className="flex items-center gap-2">
                  <span className="w-3 h-0.5 border-b border-dashed border-[#A78BFA]"></span>
                  <span className="text-[#A78BFA]">B2 Track GRU (Candidate)</span>
                </div>
              )}
              {(!visibleModelIds || visibleModelIds.includes('hybrid_residual')) && (
                <div className="flex items-center gap-2">
                  <span className="w-3 h-0.5 border-b-2 border-dotted border-[#2DD4BF]"></span>
                  <span className="text-[#2DD4BF]">B3 Hybrid Residual (Neural)</span>
                </div>
              )}
              {(!visibleModelIds || visibleModelIds.includes('persistence_stationary')) && (
                <div className="flex items-center gap-2">
                  <span className="w-3 h-0.5 border-b border-dotted border-[#94A3B8]"></span>
                  <span className="text-[#94A3B8]">B0 Stationary (Persistence)</span>
                </div>
              )}
            </>
          ) : (
            forecastPoints && forecastPoints.length > 0 && (
              <div className="flex items-center gap-2">
                <span className="w-3 h-0.5 bg-[#E6AB65] border-t border-dashed border-[#E6AB65]"></span>
                <span className="w-2 h-2 rounded-full bg-[#E6AB65]"></span>
                <span className="text-[#E6AB65]">Forecast Extrapolation (+6/12/24h)</span>
              </div>
            )
          )}

          {/* Landfall indicator in legend */}
          {landfallCandidate?.has_crossing && (
            <div className="flex items-center gap-2 pt-0.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#F43F5E] border border-white"></span>
              <span className="text-[#F43F5E] font-bold">Projected Coastline Crossing</span>
            </div>
          )}

          {/* Retrospective verification in legend */}
          {showVerification && verificationPoints && verificationPoints.length > 0 && (
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-[#CCD7E2]"></span>
              <span className="text-[#CCD7E2]">Ground-Truth Verification</span>
            </div>
          )}

          <div className="pt-1 border-t border-[#1E2E42] flex items-center justify-between text-[10px] text-[#96A8BB]">
            <span>Category:</span>
            <span className="text-[#65C4D6]">D/CS</span>
            <span className="text-[#E6AB65]">VSCS</span>
            <span className="text-[#D86F6F]">ESCS/SuCS</span>
          </div>
        </div>
      </div>
    </div>
  );
};
