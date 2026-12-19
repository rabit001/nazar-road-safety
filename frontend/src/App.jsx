import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Dashboard } from "./pages/Dashboard";
import { VideoMonitoring } from "./pages/VideoMonitoring";
import { RiskEvents } from "./pages/RiskEvents";
import { Analytics } from "./pages/Analytics";
import { CameraLocations } from "./pages/CameraLocations";
import { Settings } from "./pages/Settings";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/monitoring" element={<VideoMonitoring />} />
        <Route path="/events" element={<RiskEvents />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/cameras" element={<CameraLocations />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
