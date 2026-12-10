import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react';
import type { ReplayTimeline, ReplayStepResponse } from '../types';
import { fetchReplayTimeline, postReplayStep } from '../api';

export interface ReplayContextType {
  selectedStorm: string;
  setSelectedStorm: (storm: string) => void;
  timelineData: ReplayTimeline | null;
  currentStepIndex: number;
  setCurrentStepIndex: React.Dispatch<React.SetStateAction<number>>;
  replayStep: ReplayStepResponse | null;
  loadingStep: boolean;
  errorStep: string | null;
  isPlaying: boolean;
  setIsPlaying: (playing: boolean) => void;
  playbackSpeedMs: number;
  setPlaybackSpeedMs: (speed: number) => void;
  selectedModel: string;
  setSelectedModel: (model: string) => void;
  visibleModels: string[];
  toggleModelVisibility: (modelId: string) => void;
  selectAllModels: () => void;
  showVerification: boolean;
  setShowVerification: (show: boolean) => void;
  selectedHorizon: 'ALL' | 6 | 12 | 24;
  setSelectedHorizon: (h: 'ALL' | 6 | 12 | 24) => void;
}

const ReplayContext = createContext<ReplayContextType | null>(null);

export interface ReplayProviderProps {
  children: React.ReactNode;
  initialStormName?: string;
  onStormChange?: (storm: string) => void;
}

export const ReplayProvider: React.FC<ReplayProviderProps> = ({
  children,
  initialStormName = 'BIPARJOY',
  onStormChange,
}) => {
  const [selectedStorm, setSelectedStormState] = useState<string>(initialStormName);
  const [timelineData, setTimelineData] = useState<ReplayTimeline | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
  const [replayStep, setReplayStep] = useState<ReplayStepResponse | null>(null);
  const [loadingStep, setLoadingStep] = useState<boolean>(false);
  const [errorStep, setErrorStep] = useState<string | null>(null);

  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [playbackSpeedMs, setPlaybackSpeedMs] = useState<number>(3000);
  const [selectedModel, setSelectedModel] = useState<string>('hybrid_residual');
  const [visibleModels, setVisibleModels] = useState<string[]>([
    'constant_velocity_geodesic',
    'learned_track_gru',
    'hybrid_residual',
    'persistence_stationary',
  ]);
  // Scientific requirement: Default future retrospective truth to HIDDEN on newly initialized sessions
  const [showVerification, setShowVerification] = useState<boolean>(false);
  const [selectedHorizon, setSelectedHorizon] = useState<'ALL' | 6 | 12 | 24>('ALL');

  // Race condition token
  const activeTimelineRequestId = useRef<number>(0);
  const activeStepRequestId = useRef<number>(0);

  const setSelectedStorm = useCallback(
    (name: string) => {
      const clean = name.trim().toUpperCase();
      if (clean === selectedStorm) return;
      setSelectedStormState(clean);
      setIsPlaying(false);
      setReplayStep(null);
      setTimelineData(null);
      setCurrentStepIndex(0);
      if (onStormChange) {
        onStormChange(clean);
      }
    },
    [selectedStorm, onStormChange]
  );

  // Sync external prop if it changes
  useEffect(() => {
    if (initialStormName && initialStormName.toUpperCase() !== selectedStorm) {
      setSelectedStorm(initialStormName);
    }
  }, [initialStormName, selectedStorm, setSelectedStorm]);

  // 1. Load Timeline when storm changes (with cancellation of stale requests)
  useEffect(() => {
    if (!selectedStorm) return;
    const reqId = ++activeTimelineRequestId.current;
    setIsPlaying(false);

    fetchReplayTimeline(selectedStorm)
      .then((tl) => {
        if (reqId !== activeTimelineRequestId.current) return; // Stale request guard
        setTimelineData(tl);
        const defaultTime = tl.scenario_metadata?.default_issue_time;
        let defaultIdx = 0;
        if (defaultTime) {
          const matched = tl.timeline.findIndex(
            (t) => t.time_utc.substring(0, 19) === defaultTime.substring(0, 19)
          );
          if (matched !== -1) defaultIdx = matched;
        }
        setCurrentStepIndex(defaultIdx);
      })
      .catch((err) => {
        if (reqId !== activeTimelineRequestId.current) return;
        console.error(`Failed to load timeline for ${selectedStorm}:`, err);
        setErrorStep(`Failed to load timeline for ${selectedStorm}`);
      });
  }, [selectedStorm]);

  // 2. Load Replay Step Packet when currentStepIndex, selectedModel, or showVerification changes
  useEffect(() => {
    if (!timelineData || timelineData.timeline.length === 0) return;
    const currentStep = timelineData.timeline[currentStepIndex];
    if (!currentStep) return;

    const reqId = ++activeStepRequestId.current;
    setLoadingStep(true);
    setErrorStep(null);

    postReplayStep(
      selectedStorm,
      currentStep.time_utc,
      selectedModel,
      showVerification,
      'IMD'
    )
      .then((data) => {
        if (reqId !== activeStepRequestId.current) return; // Stale response guard
        setReplayStep(data);
        setLoadingStep(false);
      })
      .catch((err) => {
        if (reqId !== activeStepRequestId.current) return;
        console.error('Failed to synchronize replay step:', err);
        setErrorStep(err.message || 'Failed to synchronize historical replay state.');
        setLoadingStep(false);
      });
  }, [selectedStorm, timelineData, currentStepIndex, selectedModel, showVerification]);

  // 3. Playback Transport Loop
  useEffect(() => {
    if (!isPlaying || !timelineData) return;
    const interval = setInterval(() => {
      setCurrentStepIndex((prev) => {
        if (prev >= timelineData.timeline.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, playbackSpeedMs);
    return () => clearInterval(interval);
  }, [isPlaying, timelineData, playbackSpeedMs]);

  const toggleModelVisibility = useCallback((modelId: string) => {
    setVisibleModels((prev) =>
      prev.includes(modelId) ? prev.filter((m) => m !== modelId) : [...prev, modelId]
    );
  }, []);

  const selectAllModels = useCallback(() => {
    setVisibleModels([
      'constant_velocity_geodesic',
      'learned_track_gru',
      'hybrid_residual',
      'persistence_stationary',
    ]);
  }, []);

  const value = {
    selectedStorm,
    setSelectedStorm,
    timelineData,
    currentStepIndex,
    setCurrentStepIndex,
    replayStep,
    loadingStep,
    errorStep,
    isPlaying,
    setIsPlaying,
    playbackSpeedMs,
    setPlaybackSpeedMs,
    selectedModel,
    setSelectedModel,
    visibleModels,
    toggleModelVisibility,
    selectAllModels,
    showVerification,
    setShowVerification,
    selectedHorizon,
    setSelectedHorizon,
  };

  return <ReplayContext.Provider value={value}>{children}</ReplayContext.Provider>;
};

export const useReplay = (): ReplayContextType => {
  const context = useContext(ReplayContext);
  if (!context) {
    throw new Error('useReplay must be used within a ReplayProvider');
  }
  return context;
};
