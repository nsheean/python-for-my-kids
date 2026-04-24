import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import routes from './routes';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-100">
        <header className="bg-white shadow p-4 mb-6">
          <nav className="space-x-4 text-sm font-medium text-gray-700">
            <Link to="/">Home</Link>
            <Link to="/training-console">Training Console</Link>
            <Link to="/model-performance">Model Performance</Link>
            <Link to="/model-inference">Model Inference</Link>
            <Link to="/sensor-upload">Sensor Upload</Link>
          </nav>
        </header>

        <main className="max-w-5xl mx-auto px-4">
          <Routes>
            {routes.map((route, index) => (
              <Route key={index} path={route.path} element={route.element} />
            ))}
          </Routes>
        </main>

        <footer className="mt-10 text-center text-xs text-gray-500 border-t pt-4 pb-6">
          Author: Nathanael Sheean  
          Version: Refer to `VERSION.txt` for the current version.  
          Last updated: See commit history for details.
        </footer>
      </div>
    </Router>
  );
}

export default App;
