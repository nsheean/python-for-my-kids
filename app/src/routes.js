import React from 'react';
import { Route } from 'react-router-dom';

import TrainingConsole from './pages/TrainingConsole';
import ModelPerformance from './pages/ModelPerformance';
import ModelInference from './pages/ModelInference';
import SensorUpload from './pages/SensorUpload';

const routes = [
  {
    path: '/',
    element: <div><h1 className="text-2xl font-bold mb-4">Welcome to the BIMv3 Dashboard</h1></div>
  },
  {
    path: '/training-console',
    element: <TrainingConsole />
  },
  {
    path: '/model-performance',
    element: <ModelPerformance />
  },
  {
    path: '/model-inference',
    element: <ModelInference />
  },
  {
    path: '/sensor-upload',
    element: <SensorUpload />
  }
];

export default routes;
