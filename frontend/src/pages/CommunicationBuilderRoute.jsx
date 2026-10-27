import React from "react";
import { Navigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import CommunicationBuilder from "./CommunicationBuilder";

// Signed-in parents get the full-screen builder in the dashboard; everyone else gets the simple on-device page.
export default function CommunicationBuilderRoute() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-[#4B4567]">
        <div role="status" className="text-sm tracking-[0.2em] uppercase">Loading</div>
      </div>
    );
  }
  return user ? <Navigate to="/dashboard?open=comm-builder" replace /> : <CommunicationBuilder />;
}
