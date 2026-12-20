import { useEffect, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { architect, client, portals } from "@/lib/env";
import heroPhoto from "@/assets/hero-main.webp";

function TickButton({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex min-h-12 touch-manipulation items-center justify-center border border-white/70 px-7 py-3.5 text-xs uppercase tracking-widest-xl text-white transition-colors hover:bg-white hover:text-foreground focus-visible:outline focus-visible:outline-offset-4 focus-visible:outline-white"
    >
      {children}
    </a>
  );
}

export function Hero() {
  const { hash } = useLocation();
  useEffect(() => {
    // Old public links pointed at sections of the homepage.
    if (hash === "#client-portal") window.location.replace(client.signup);
    if (hash === "#architect-workspace") window.location.replace(architect.signup);
  }, [hash]);

  return (
    <section className="relative flex min-h-screen items-center overflow-hidden bg-foreground pb-16 pt-32">
      <img
        src={heroPhoto}
        alt="A modern family home managed on BuildWisely"
        className="pointer-events-none absolute inset-0 h-full w-full object-cover"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-gradient-to-r from-black/75 via-black/45 to-black/20"
      />

      <div className="container relative text-white">
        <p className="text-xs uppercase tracking-widest-xl text-white/70">
          Construction Management
        </p>
        <h1 className="mt-6 max-w-2xl text-5xl leading-[1.1] text-balance md:text-6xl lg:text-7xl">
          Every build, managed with clarity.
        </h1>
        <p className="mt-6 max-w-md leading-relaxed text-white/80">
          BuildWisely connects clients, architects, and project managers in
          one dynamic workspace — budgets, phases, documents, and approvals,
          all in one clear view from first site visit to final handover.
        </p>

        <p className="mt-10 text-sm font-medium">Register as</p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          {portals.map(({ label, signup }) => (
            <TickButton key={label} href={signup}>{label}</TickButton>
          ))}
        </div>
      </div>
    </section>
  );
}
