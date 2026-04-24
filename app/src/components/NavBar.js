import React from 'react';
import { Link } from 'react-router-dom';

function NavBar() {
  return (
    <header className="bg-white shadow-md p-4 mb-4">
      <h1 className="text-xl font-bold text-gray-800">BIMv3 Diagnostics Dashboard</h1>
      <nav className="mt-2 flex gap-4 text-blue-600 text-sm">
        <Link to="/" className="hover:underline">Dashboard</Link>
        <Link to="/upload" className="hover:underline">Sensor Upload</Link>
        <Link to="/inference" className="hover:underline">Model Inference</Link>
        <Link to="/training" className="hover:underline">Training Console</Link>
      </nav>
    </header>
  );
}

export default NavBar;
