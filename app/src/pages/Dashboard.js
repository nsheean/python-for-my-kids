import React from 'react';

// Import all visual diagnostic components
import ModelPerformancePanel from '../dashboard/model_performance_panel';
import RewardPlot from '../dashboard/reward_plot';
import ForecastDriftTracker from '../../scripts/tools/visualizations/forecast_drift_tracker';
import ModelPerformancePlots from '../../scripts/tools/visualizations/model_performance_plots';
import RewardDistributionPlotter from '../../scripts/tools/visualizations/reward_distribution_plotter';
import SensorLoadPlotter from '../../scripts/tools/visualizations/sensor_load_plotter';
import RewardTrendChangeDetector from '../../scripts/tools/visualizations/reward_trend_change_detector';
import TrainingDiagnosticsPlotter from '../../scripts/tools/visualizations/training_diagnostics_plotter';
import ConfusionMatrixOverlay from '../../scripts/tools/visualizations/confusion_matrix_overlay';

function Dashboard() {
  return (
    <div className="grid grid-cols-1 gap-6">
      <ModelPerformancePanel />
      <RewardPlot />
      <ForecastDriftTracker />
      <ModelPerformancePlots />
      <RewardDistributionPlotter />
      <SensorLoadPlotter />
      <RewardTrendChangeDetector />
      <TrainingDiagnosticsPlotter />
      <ConfusionMatrixOverlay />
    </div>
  );
}

export default Dashboard;
