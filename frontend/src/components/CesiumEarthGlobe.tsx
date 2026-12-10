import React, { useEffect, useRef, useState, useCallback } from 'react';
import * as Cesium from 'cesium';
import type {
  ReplayStepResponse,
  ObservationPoint,
  ReplayForecastPoint,
  ReplayVerificationHorizon,
} from '../types';

export interface CameraTelemetry {
  altitudeKm: number;
  pitchDeg: number;
  headingDeg: number;
  nadirLat: number;
  nadirLon: number;
}

interface CesiumEarthGlobeProps {
  replayStep: ReplayStepResponse | null;
  selectedStormName: string;
  selectedModel: string;
  visibleModels: string[];
  showVerification: boolean;
  selectedHorizon: 'ALL' | 6 | 12 | 24;
  onCameraChange?: (telemetry: CameraTelemetry) => void;
  flyInTrigger?: number;
  onFlyInProgress?: (progress: number, active: boolean) => void;
  cameraPreset?: 'orbital' | 'arabian' | 'bay_of_bengal' | 'equatorial' | 'nadir' | 'oblique' | 'focus';
}

export const CesiumEarthGlobe: React.FC<CesiumEarthGlobeProps> = ({
  replayStep,
  selectedStormName,
  selectedModel,
  visibleModels,
  showVerification,
  selectedHorizon,
  onCameraChange,
  flyInTrigger,
  onFlyInProgress,
  cameraPreset,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const [globeReady, setGlobeReady] = useState(false);

  // Initialize Cesium Viewer
  useEffect(() => {
    if (!containerRef.current) return;

    // Offline-first: disable Cesium Ion authentication
    Cesium.Ion.defaultAccessToken = '';

    // Fix base URL
    if (typeof window !== 'undefined') {
      (window as any).CESIUM_BASE_URL = '/cesium/';
    }

    let viewer: Cesium.Viewer | null = null;

    try {
      viewer = new Cesium.Viewer(containerRef.current, {
        animation: false,
        baseLayer: false, // Prevents default Cesium Ion online asset lookup
        baseLayerPicker: false,
        fullscreenButton: false,
        geocoder: false,
        homeButton: false,
        infoBox: false,
        sceneModePicker: false,
        selectionIndicator: false,
        timeline: false,
        navigationHelpButton: false,
        navigationInstructionsInitiallyVisible: false,
        scene3DOnly: true,
        shouldAnimate: true,
      });

      viewerRef.current = viewer;

      // Styling: dark moody atmospheric palette matching Stitch design
      viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#0B1317');
      viewer.scene.backgroundColor = Cesium.Color.fromCssColorString('#05080A');
      viewer.scene.globe.enableLighting = false;

      if (viewer.scene.skyBox) viewer.scene.skyBox.show = false;
      if (viewer.scene.sun) viewer.scene.sun.show = false;
      if (viewer.scene.moon) viewer.scene.moon.show = false;

      // Ellipsoid terrain
      viewer.terrainProvider = new Cesium.EllipsoidTerrainProvider();

      // Local NaturalEarthII offline imagery provider
      try {
        Cesium.TileMapServiceImageryProvider.fromUrl('/cesium/Assets/Textures/NaturalEarthII')
          .then((provider) => {
            if (viewer && !viewer.isDestroyed()) {
              const layer = viewer.imageryLayers.addImageryProvider(provider);
              layer.alpha = 0.65;
              layer.brightness = 0.6;
              layer.contrast = 1.35;
            }
          })
          .catch((err) => {
            console.warn('Cesium offline NaturalEarthII provider fallback:', err);
          });
      } catch (err) {
        console.warn('Cesium imagery init error:', err);
      }

      // Initial Camera: Orbital North Indian Ocean view (altitude ~9,450 km)
      viewer.camera.setView({
        destination: Cesium.Cartesian3.fromDegrees(75.0, 15.0, 9450000),
        orientation: {
          heading: Cesium.Math.toRadians(0),
          pitch: Cesium.Math.toRadians(-85),
          roll: 0.0,
        },
      });

      // Camera change listener for telemetry HUD
      viewer.camera.changed.addEventListener(() => {
        if (!viewer || viewer.isDestroyed()) return;
        const carto = viewer.camera.positionCartographic;
        if (carto && onCameraChange) {
          onCameraChange({
            altitudeKm: Math.round(carto.height / 1000),
            pitchDeg: Math.round(Cesium.Math.toDegrees(viewer.camera.pitch) * 10) / 10,
            headingDeg: Math.round(Cesium.Math.toDegrees(viewer.camera.heading) * 10) / 10,
            nadirLat: Math.round(Cesium.Math.toDegrees(carto.latitude) * 100) / 100,
            nadirLon: Math.round(Cesium.Math.toDegrees(carto.longitude) * 100) / 100,
          });
        }
      });

      setGlobeReady(true);
    } catch (e) {
      console.error('Cesium Viewer initialization failed:', e);
    }

    return () => {
      if (viewer && !viewer.isDestroyed()) {
        try {
          viewer.destroy();
        } catch (e) {
          console.error('Error destroying Cesium viewer:', e);
        }
      }
      viewerRef.current = null;
    };
  }, []);

  // Compute Optimal Dynamic Bounding Frame for Forecast Focus
  const getOptimalFocusCoordinates = useCallback(() => {
    const historical = replayStep?.historical_track || [];
    const latestObs = historical.length > 0 ? historical[historical.length - 1] : null;
    if (!latestObs) {
      return { lon: 75.0, lat: 15.0, alt: 9450000, pitch: -85, heading: 0 };
    }

    let minLat = latestObs.latitude;
    let maxLat = latestObs.latitude;
    let minLon = latestObs.longitude;
    let maxLon = latestObs.longitude;

    const allModels = replayStep?.module_b?.all_models;
    if (allModels) {
      Object.values(allModels).forEach((m) => {
        m.forecast_points?.forEach((p) => {
          minLat = Math.min(minLat, p.predicted_latitude);
          maxLat = Math.max(maxLat, p.predicted_latitude);
          minLon = Math.min(minLon, p.predicted_longitude);
          maxLon = Math.max(maxLon, p.predicted_longitude);
        });
      });
    }

    const lf = replayStep?.module_b?.landfall_candidate;
    if (lf?.has_crossing && lf.crossing_latitude && lf.crossing_longitude) {
      minLat = Math.min(minLat, lf.crossing_latitude);
      maxLat = Math.max(maxLat, lf.crossing_latitude);
      minLon = Math.min(minLon, lf.crossing_longitude);
      maxLon = Math.max(maxLon, lf.crossing_longitude);
    }

    const centerLat = (minLat + maxLat) / 2.0;
    const centerLon = (minLon + maxLon) / 2.0;
    const latSpan = maxLat - minLat;
    const lonSpan = maxLon - minLon;
    const maxSpanDeg = Math.max(latSpan, lonSpan, 2.5);

    // Altitude dynamically proportional to trajectory dispersion
    const targetAlt = Math.max(480000, Math.min(1050000, maxSpanDeg * 160000));
    // Offset camera southward to look forward/northward along the trajectory path
    const cameraLat = centerLat - (targetAlt / 240000);

    return {
      lon: centerLon,
      lat: cameraLat,
      alt: targetAlt,
      pitch: -58,
      heading: 350,
    };
  }, [replayStep]);

  // Handle Camera Presets
  const applyPreset = useCallback(
    (preset: string) => {
      const viewer = viewerRef.current;
      if (!viewer || viewer.isDestroyed()) return;

      switch (preset) {
        case 'orbital':
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(75.0, 15.0, 9450000),
            orientation: {
              heading: Cesium.Math.toRadians(0),
              pitch: Cesium.Math.toRadians(-85),
              roll: 0,
            },
            duration: 1.8,
          });
          break;
        case 'arabian':
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(66.0, 18.0, 3200000),
            orientation: {
              heading: Cesium.Math.toRadians(0),
              pitch: Cesium.Math.toRadians(-65),
              roll: 0,
            },
            duration: 1.8,
          });
          break;
        case 'bay_of_bengal':
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(88.0, 16.0, 3200000),
            orientation: {
              heading: Cesium.Math.toRadians(0),
              pitch: Cesium.Math.toRadians(-65),
              roll: 0,
            },
            duration: 1.8,
          });
          break;
        case 'equatorial':
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(75.0, 0.0, 5500000),
            orientation: {
              heading: Cesium.Math.toRadians(0),
              pitch: Cesium.Math.toRadians(-75),
              roll: 0,
            },
            duration: 1.8,
          });
          break;
        case 'nadir': {
          const carto = viewer.camera.positionCartographic;
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(
              Cesium.Math.toDegrees(carto.longitude),
              Cesium.Math.toDegrees(carto.latitude),
              carto.height
            ),
            orientation: {
              heading: viewer.camera.heading,
              pitch: Cesium.Math.toRadians(-90),
              roll: 0,
            },
            duration: 1.2,
          });
          break;
        }
        case 'oblique': {
          const carto = viewer.camera.positionCartographic;
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(
              Cesium.Math.toDegrees(carto.longitude),
              Math.max(-10, Cesium.Math.toDegrees(carto.latitude) - 4),
              Math.min(carto.height, 1200000)
            ),
            orientation: {
              heading: Cesium.Math.toRadians(348),
              pitch: Cesium.Math.toRadians(-55),
              roll: 0,
            },
            duration: 1.5,
          });
          break;
        }
        case 'focus': {
          const opt = getOptimalFocusCoordinates();
          viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(opt.lon, opt.lat, opt.alt),
            orientation: {
              heading: Cesium.Math.toRadians(opt.heading),
              pitch: Cesium.Math.toRadians(opt.pitch),
              roll: 0,
            },
            duration: 2.0,
            easingFunction: Cesium.EasingFunction.QUADRATIC_IN_OUT,
          });
          break;
        }
        default:
          break;
      }
    },
    [getOptimalFocusCoordinates]
  );

  useEffect(() => {
    if (cameraPreset) {
      applyPreset(cameraPreset);
    }
  }, [cameraPreset, applyPreset]);

  // Handle Cinematic Regional Fly-In Sequence
  useEffect(() => {
    if (!flyInTrigger || !globeReady) return;
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;

    const opt = getOptimalFocusCoordinates();

    if (onFlyInProgress) onFlyInProgress(0, true);

    const startTime = performance.now();
    const flightDurationMs = 3200;

    const progressTimer = setInterval(() => {
      const elapsed = performance.now() - startTime;
      const pct = Math.min(100, Math.round((elapsed / flightDurationMs) * 100));
      if (onFlyInProgress) onFlyInProgress(pct, pct < 100);
      if (pct >= 100) clearInterval(progressTimer);
    }, 100);

    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(opt.lon, opt.lat, opt.alt),
      orientation: {
        heading: Cesium.Math.toRadians(opt.heading),
        pitch: Cesium.Math.toRadians(opt.pitch),
        roll: 0.0,
      },
      duration: flightDurationMs / 1000,
      easingFunction: Cesium.EasingFunction.QUADRATIC_IN_OUT,
      complete: () => {
        clearInterval(progressTimer);
        if (onFlyInProgress) onFlyInProgress(100, false);
      },
      cancel: () => {
        clearInterval(progressTimer);
        if (onFlyInProgress) onFlyInProgress(100, false);
      },
    });

    return () => clearInterval(progressTimer);
  }, [flyInTrigger, globeReady, getOptimalFocusCoordinates, onFlyInProgress]);

  // Update 3D Geospatial Entities with Semantic LOD & Collision-Free Placement
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed() || !globeReady) return;

    viewer.entities.removeAll();

    const historical = replayStep?.historical_track || [];
    const latestObs = historical.length > 0 ? historical[historical.length - 1] : null;

    // LOD Distance Thresholds:
    // Focus altitude: < 900,000m
    // Regional altitude: 900,000m - 3,200,000m
    // Global orbital: > 3,200,000m
    const ddcFocus = new Cesium.DistanceDisplayCondition(0.0, 950000.0);
    const ddcRegional = new Cesium.DistanceDisplayCondition(0.0, 3500000.0);
    const ddcGlobalOnly = new Cesium.DistanceDisplayCondition(3000000.0, Number.POSITIVE_INFINITY);

    // 1. Observed Historical Track (t <= T0)
    if (historical.length > 1) {
      const coords: number[] = [];
      historical.forEach((pt: ObservationPoint) => {
        coords.push(pt.longitude, pt.latitude);
      });

      viewer.entities.add({
        name: 'Observed Track',
        polyline: {
          positions: Cesium.Cartesian3.fromDegreesArray(coords),
          width: 3.5,
          material: new Cesium.PolylineGlowMaterialProperty({
            glowPower: 0.2,
            color: Cesium.Color.fromCssColorString('#FAF9F4'),
          }),
          clampToGround: true,
        },
      });

      // Subtle milestone dots without massive text labels (eliminates historical clutter)
      historical.forEach((pt: ObservationPoint, idx: number) => {
        const isLatest = idx === historical.length - 1;
        if (!isLatest && idx % 4 === 0) {
          viewer.entities.add({
            name: `Fix #${idx + 1}`,
            position: Cesium.Cartesian3.fromDegrees(pt.longitude, pt.latitude, 50),
            point: {
              pixelSize: 4,
              color: Cesium.Color.fromCssColorString('#BFC8CC'),
              outlineColor: Cesium.Color.fromCssColorString('#0B1317'),
              outlineWidth: 1,
              distanceDisplayCondition: ddcRegional,
            },
          });
        }
      });
    }

    const stormLabel =
      replayStep?.display_name ||
      (replayStep?.storm_name
        ? `${replayStep.storm_name}${replayStep.season_year ? ` (${replayStep.season_year})` : ''}`
        : selectedStormName);

    // 2. Global Storm Identifier (Only visible at Global orbital altitude)
    if (latestObs) {
      viewer.entities.add({
        name: 'Global Cyclone Marker',
        position: Cesium.Cartesian3.fromDegrees(latestObs.longitude, latestObs.latitude, 2000),
        point: {
          pixelSize: 12,
          color: Cesium.Color.fromCssColorString('#4FB5B0'),
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
          distanceDisplayCondition: ddcGlobalOnly,
        },
        label: {
          text: `TC ${stormLabel}\n${latestObs.latitude.toFixed(1)}°N, ${latestObs.longitude.toFixed(1)}°E`,
          font: 'bold 11px Space Mono, monospace',
          fillColor: Cesium.Color.WHITE,
          showBackground: true,
          backgroundColor: Cesium.Color.fromCssColorString('#0B1317').withAlpha(0.9),
          backgroundPadding: new Cesium.Cartesian2(8, 4),
          pixelOffset: new Cesium.Cartesian2(0, -24),
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          distanceDisplayCondition: ddcGlobalOnly,
        },
      });
    }

    // 3. T0 Causal Anchor (Visible at Regional and Focus altitudes)
    if (latestObs) {
      const windKt = latestObs.imd_wind_speed_knots ?? (latestObs as any).wind_speed_knots ?? 85;
      const mslpHpa = latestObs.imd_central_pressure_hpa ?? (latestObs as any).central_pressure_hpa ?? 960;
      const cat = (latestObs as any).imd_category ?? (latestObs as any).category ?? 'VSCS';

      viewer.entities.add({
        name: 'T0 Causal Anchor',
        position: Cesium.Cartesian3.fromDegrees(latestObs.longitude, latestObs.latitude, 100),
        point: {
          pixelSize: 10,
          color: Cesium.Color.fromCssColorString('#38BDF8'),
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
          distanceDisplayCondition: ddcRegional,
        },
        label: {
          text: `T₀ CAUSAL ANCHOR // ${stormLabel}\n${latestObs.latitude.toFixed(2)}°N, ${latestObs.longitude.toFixed(2)}°E\nWIND: ${windKt} kt (3-min IMD) | MSLP: ${mslpHpa} hPa [${cat}]`,
          font: 'bold 10px Space Mono, monospace',
          fillColor: Cesium.Color.WHITE,
          showBackground: true,
          backgroundColor: Cesium.Color.fromCssColorString('#111B28').withAlpha(0.92),
          backgroundPadding: new Cesium.Cartesian2(8, 5),
          pixelOffset: new Cesium.Cartesian2(0, -28),
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          distanceDisplayCondition: ddcFocus,
        },
      });
    }

    // 4. Multi-Model Forecast Trajectories & Intelligent Collision-Free Endpoints
    const allModels = replayStep?.module_b?.all_models;
    if (latestObs && allModels) {
      // B1: Constant Velocity Geodesic (Copper)
      if (visibleModels.includes('constant_velocity_geodesic') && allModels.constant_velocity_geodesic) {
        const b1Pts = allModels.constant_velocity_geodesic.forecast_points || [];
        const filteredB1 =
          selectedHorizon === 'ALL'
            ? b1Pts
            : b1Pts.filter((p: ReplayForecastPoint) => p.lead_time_hours <= selectedHorizon);

        if (filteredB1.length > 0) {
          const coords = [latestObs.longitude, latestObs.latitude];
          filteredB1.forEach((p: ReplayForecastPoint) =>
            coords.push(p.predicted_longitude, p.predicted_latitude)
          );

          viewer.entities.add({
            name: 'B1 Geodesic',
            polyline: {
              positions: Cesium.Cartesian3.fromDegreesArray(coords),
              width: 2.5,
              material: Cesium.Color.fromCssColorString('#C57A49'),
              clampToGround: true,
            },
          });

          // Endpoint badge: Staggered top-left to avoid overlap with B2/B3
          const endPt = filteredB1[filteredB1.length - 1];
          viewer.entities.add({
            position: Cesium.Cartesian3.fromDegrees(endPt.predicted_longitude, endPt.predicted_latitude, 80),
            point: {
              pixelSize: 6,
              color: Cesium.Color.fromCssColorString('#C57A49'),
              outlineColor: Cesium.Color.WHITE,
              outlineWidth: 1.5,
              distanceDisplayCondition: ddcRegional,
            },
            label: {
              text: `B1 V0 (+${endPt.lead_time_hours}h)\n${endPt.predicted_latitude.toFixed(1)}°N, ${endPt.predicted_longitude.toFixed(1)}°E`,
              font: '9px Space Mono, monospace',
              fillColor: Cesium.Color.fromCssColorString('#FFDBC8'),
              showBackground: true,
              backgroundColor: Cesium.Color.fromCssColorString('#431C00').withAlpha(0.85),
              backgroundPadding: new Cesium.Cartesian2(4, 2),
              pixelOffset: new Cesium.Cartesian2(-12, -12),
              horizontalOrigin: Cesium.HorizontalOrigin.RIGHT,
              verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
              distanceDisplayCondition: ddcFocus,
            },
          });
        }
      }

      // B2: Learned Track GRU (Violet Dashed)
      if (visibleModels.includes('learned_track_gru') && allModels.learned_track_gru) {
        const b2Pts = allModels.learned_track_gru.forecast_points || [];
        const filteredB2 =
          selectedHorizon === 'ALL'
            ? b2Pts
            : b2Pts.filter((p: ReplayForecastPoint) => p.lead_time_hours <= selectedHorizon);

        if (filteredB2.length > 0) {
          const coords = [latestObs.longitude, latestObs.latitude];
          filteredB2.forEach((p: ReplayForecastPoint) =>
            coords.push(p.predicted_longitude, p.predicted_latitude)
          );

          viewer.entities.add({
            name: 'B2 GRU',
            polyline: {
              positions: Cesium.Cartesian3.fromDegreesArray(coords),
              width: 2.5,
              material: new Cesium.PolylineDashMaterialProperty({
                color: Cesium.Color.fromCssColorString('#9584AF'),
                dashLength: 16.0,
              }),
              clampToGround: true,
            },
          });

          // Endpoint badge: Staggered top-right to avoid overlap
          const endPt = filteredB2[filteredB2.length - 1];
          viewer.entities.add({
            position: Cesium.Cartesian3.fromDegrees(endPt.predicted_longitude, endPt.predicted_latitude, 80),
            point: {
              pixelSize: 6,
              color: Cesium.Color.fromCssColorString('#9584AF'),
              outlineColor: Cesium.Color.WHITE,
              outlineWidth: 1.5,
              distanceDisplayCondition: ddcRegional,
            },
            label: {
              text: `B2 GRU (+${endPt.lead_time_hours}h)\n${endPt.predicted_latitude.toFixed(1)}°N, ${endPt.predicted_longitude.toFixed(1)}°E`,
              font: '9px Space Mono, monospace',
              fillColor: Cesium.Color.fromCssColorString('#E9D5FF'),
              showBackground: true,
              backgroundColor: Cesium.Color.fromCssColorString('#2E1065').withAlpha(0.85),
              backgroundPadding: new Cesium.Cartesian2(4, 2),
              pixelOffset: new Cesium.Cartesian2(12, -12),
              horizontalOrigin: Cesium.HorizontalOrigin.LEFT,
              verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
              distanceDisplayCondition: ddcFocus,
            },
          });
        }
      }

      // B3: Physics-Guided Hybrid Residual (Teal Glow) - High Priority Display
      if (visibleModels.includes('hybrid_residual') && allModels.hybrid_residual) {
        const b3Pts = allModels.hybrid_residual.forecast_points || [];
        const filteredB3 =
          selectedHorizon === 'ALL'
            ? b3Pts
            : b3Pts.filter((p: ReplayForecastPoint) => p.lead_time_hours <= selectedHorizon);

        if (filteredB3.length > 0) {
          const coords = [latestObs.longitude, latestObs.latitude];
          filteredB3.forEach((p: ReplayForecastPoint) =>
            coords.push(p.predicted_longitude, p.predicted_latitude)
          );

          viewer.entities.add({
            name: 'B3 Hybrid',
            polyline: {
              positions: Cesium.Cartesian3.fromDegreesArray(coords),
              width: 4.0,
              material: new Cesium.PolylineGlowMaterialProperty({
                glowPower: 0.25,
                color: Cesium.Color.fromCssColorString('#3D7D7A'),
              }),
              clampToGround: true,
            },
          });

          // Lead horizon dots (+6h, +12h, +24h)
          filteredB3.forEach((p: ReplayForecastPoint, idx: number) => {
            const isTerminal = idx === filteredB3.length - 1;
            viewer.entities.add({
              name: `B3 +${p.lead_time_hours}h`,
              position: Cesium.Cartesian3.fromDegrees(p.predicted_longitude, p.predicted_latitude, 100),
              point: {
                pixelSize: isTerminal ? 8 : 6,
                color: Cesium.Color.fromCssColorString('#4FB5B0'),
                outlineColor: Cesium.Color.WHITE,
                outlineWidth: 2,
                distanceDisplayCondition: ddcRegional,
              },
              label: {
                text: `B3 HYBRID +${p.lead_time_hours}h\n${p.predicted_latitude.toFixed(1)}°N, ${p.predicted_longitude.toFixed(1)}°E`,
                font: 'bold 9px Space Mono, monospace',
                fillColor: Cesium.Color.WHITE,
                showBackground: true,
                backgroundColor: Cesium.Color.fromCssColorString('#0B1317').withAlpha(0.92),
                backgroundPadding: new Cesium.Cartesian2(5, 3),
                pixelOffset: new Cesium.Cartesian2(0, 16),
                horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
                verticalOrigin: Cesium.VerticalOrigin.TOP,
                distanceDisplayCondition: ddcFocus,
              },
            });
          });
        }
      }

      // B0: Persistence Stationary (Slate Point)
      if (visibleModels.includes('persistence_stationary')) {
        viewer.entities.add({
          name: 'B0 Stationary',
          position: Cesium.Cartesian3.fromDegrees(latestObs.longitude, latestObs.latitude, 50),
          ellipse: {
            semiMinorAxis: 15000,
            semiMajorAxis: 15000,
            material: Cesium.Color.fromCssColorString('#7C888E').withAlpha(0.4),
            height: 50,
          },
        });
      }
    }

    // 5. Retrospective Truth (t > T0) (Emerald Dashed)
    const horizons = (replayStep?.verification?.horizons || []).filter(
      (h) => h.observed_longitude != null && h.observed_latitude != null
    );
    if (showVerification && latestObs && horizons.length > 0) {
      const coords: number[] = [latestObs.longitude, latestObs.latitude];
      horizons.forEach((h: ReplayVerificationHorizon) => {
        if (h.observed_longitude != null && h.observed_latitude != null) {
          coords.push(h.observed_longitude, h.observed_latitude);
        }
      });

      viewer.entities.add({
        name: 'Retrospective Truth',
        polyline: {
          positions: Cesium.Cartesian3.fromDegreesArray(coords),
          width: 2.8,
          material: new Cesium.PolylineDashMaterialProperty({
            color: Cesium.Color.fromCssColorString('#34D399'),
            dashLength: 12.0,
          }),
          clampToGround: true,
        },
      });

      const lastVer = horizons[horizons.length - 1];
      if (lastVer && lastVer.observed_longitude != null && lastVer.observed_latitude != null) {
        viewer.entities.add({
          position: Cesium.Cartesian3.fromDegrees(
            lastVer.observed_longitude,
            lastVer.observed_latitude,
            100
          ),
          point: {
            pixelSize: 7,
            color: Cesium.Color.fromCssColorString('#34D399'),
            outlineColor: Cesium.Color.WHITE,
            outlineWidth: 1.5,
            distanceDisplayCondition: ddcRegional,
          },
          label: {
            text: `VERIFIED TRUTH (+${lastVer.lead_time_hours}h)\n${lastVer.observed_latitude.toFixed(1)}°N, ${lastVer.observed_longitude.toFixed(1)}°E`,
            font: 'bold 9px Space Mono, monospace',
            fillColor: Cesium.Color.fromCssColorString('#A7F3D0'),
            showBackground: true,
            backgroundColor: Cesium.Color.fromCssColorString('#064E3B').withAlpha(0.9),
            backgroundPadding: new Cesium.Cartesian2(5, 3),
            pixelOffset: new Cesium.Cartesian2(16, 0),
            horizontalOrigin: Cesium.HorizontalOrigin.LEFT,
            verticalOrigin: Cesium.VerticalOrigin.CENTER,
            distanceDisplayCondition: ddcFocus,
          },
        });
      }
    }

    // 6. Landfall Candidate Callout Beacon
    const landfall = replayStep?.module_b?.landfall_candidate;
    if (
      landfall &&
      landfall.has_crossing &&
      landfall.crossing_latitude &&
      landfall.crossing_longitude
    ) {
      viewer.entities.add({
        name: 'Landfall Intercept Candidate',
        position: Cesium.Cartesian3.fromDegrees(
          landfall.crossing_longitude,
          landfall.crossing_latitude,
          200
        ),
        point: {
          pixelSize: 10,
          color: Cesium.Color.fromCssColorString('#BA1A1A'),
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
          distanceDisplayCondition: ddcRegional,
        },
        label: {
          text: `COASTLINE CROSSING: ${landfall.intercepted_territory ?? 'COASTLINE'}\n~+${landfall.lead_time_hours?.toFixed(1) ?? '18'}h (${landfall.crossing_latitude.toFixed(2)}°N, ${landfall.crossing_longitude.toFixed(2)}°E)\n*Experimental Projection (Ref: IMD Advisory)`,
          font: 'bold 9px Space Mono, monospace',
          fillColor: Cesium.Color.fromCssColorString('#FFDAD6'),
          showBackground: true,
          backgroundColor: Cesium.Color.fromCssColorString('#410002').withAlpha(0.92),
          backgroundPadding: new Cesium.Cartesian2(8, 4),
          pixelOffset: new Cesium.Cartesian2(0, -28),
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          distanceDisplayCondition: ddcFocus,
        },
      });
    }
  }, [
    replayStep,
    selectedStormName,
    selectedModel,
    visibleModels,
    showVerification,
    selectedHorizon,
    globeReady,
  ]);

  return (
    <div className="relative w-full h-full select-none overflow-hidden bg-[#05080A]">
      <div ref={containerRef} className="w-full h-full" />
    </div>
  );
};
