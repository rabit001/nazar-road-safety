import { useEffect, useState } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { fetchHealth } from "../api/client";

export function Layout({ title, subtitle, children }) {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch(() => {
        if (active) setHealth({ status: "unavailable", database: "unavailable" });
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex min-h-screen bg-[#080e1a] text-slate-100">
      <Sidebar />
      <div className="flex flex-1 flex-col">
        <Header title={title} subtitle={subtitle} health={health} />
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
