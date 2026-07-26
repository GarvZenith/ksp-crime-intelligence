import { Route, Routes } from "react-router-dom";

import { AuthProvider, useAuth } from "./auth/AuthContext";
import Shell from "./components/layout/Shell";
import AISearch from "./pages/AISearch";
import AlertDetail from "./pages/AlertDetail";
import Alerts from "./pages/Alerts";
import AuditTrail from "./pages/AuditTrail";
import Cases from "./pages/Cases";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import MapView from "./pages/MapView";
import NetworkPage from "./pages/NetworkPage";
import Offenders from "./pages/Offenders";
import Predictive from "./pages/Predictive";
import Reports from "./pages/Reports";

/** Auth guard — bina sign-in ke koi bhi page nahi khulta. */
function Gate() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="font-mono text-[12px] uppercase tracking-[0.25em] text-slate-600">
          Verifying session…
        </div>
      </div>
    );
  }
  if (!user) return <Login />;

  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/map" element={<MapView />} />
        <Route path="/network" element={<NetworkPage />} />
        <Route path="/cases" element={<Cases />} />
        <Route path="/offenders" element={<Offenders />} />
        <Route path="/search" element={<AISearch />} />
        <Route path="/predictive" element={<Predictive />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/alerts/:alertId" element={<AlertDetail />} />
        <Route path="/reports" element={<Reports />} />
        {/* SCRB_ADMIN only — page khud role check karta hai */}
        <Route path="/audit" element={<AuditTrail />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Gate />
    </AuthProvider>
  );
}
