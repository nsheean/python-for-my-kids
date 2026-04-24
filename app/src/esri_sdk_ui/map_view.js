import React, { useEffect, useRef } from 'react';

function MapView() {
  const mapRef = useRef(null);

  useEffect(() => {
    // Load Esri modules dynamically
    const loadEsriModules = async () => {
      const [Map, SceneView, SceneLayer] = await Promise.all([
        window.require(["esri/Map"]),
        window.require(["esri/views/SceneView"]),
        window.require(["esri/layers/SceneLayer"]),
      ]);

      const map = new Map({
        basemap: "streets-navigation-vector",
        ground: "world-elevation"
      });

      const view = new SceneView({
        container: mapRef.current,
        map: map,
        camera: {
          position: {
            x: -73.995, // Manhattan coordinates (example)
            y: 40.729,
            z: 500
          },
          tilt: 60
        }
      });

      // Example BIM Layer (replace URL with yours)
      const bimSceneLayer = new SceneLayer({
        url: "https://tiles.arcgis.com/tiles/jBr1oMNitiqVcCtD/arcgis/rest/services/NYU_BIM_Model/SceneServer/layers/0"
      });

      map.add(bimSceneLayer);
    };

    loadEsriModules();
  }, []);

  return (
    <div>
      <h2 className="text-lg font-bold mb-2">3D BIM Scene View</h2>
      <div
        ref={mapRef}
        style={{ height: "500px", width: "100%", borderRadius: "0.5rem", border: "1px solid #ccc" }}
      />
    </div>
  );
}

export default MapView;
