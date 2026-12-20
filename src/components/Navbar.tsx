import { useState } from "react";
import { Link } from "react-router-dom";
import { Menu, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { portals } from "@/lib/env";

const NAV_LINKS = [
  { label: "Home", to: "/" },
  { label: "About", to: "/about" },
  { label: "About Us", to: "/about", indent: true },
  { label: "How It Works", to: "/how-it-works", indent: true },
  { label: "Consultation", to: "/consultation" },
  { label: "Platform", to: "/platform" },
];

interface NavbarProps {
  transparent?: boolean;
}

export function Navbar({ transparent = false }: NavbarProps) {
  const [open, setOpen] = useState(false);
  const dark = transparent && !open;

  return (
    <header
      className={cn(
        "fixed inset-x-0 top-0 z-50 transition-colors",
        dark ? "pointer-events-none bg-gradient-to-b from-black/40 to-transparent" : "border-b border-border bg-background"
      )}
    >
      <div className="container flex items-center justify-between py-6">
        <Link
          to="/"
          className={cn(
            "pointer-events-auto font-sans text-[15px] tracking-[0.2em]",
            dark ? "text-white" : "text-foreground"
          )}
        >
          <span className="font-semibold">BUILD</span>
          <span className="font-light">WISELY</span>
        </Link>

        <button
          aria-label={open ? "Close menu" : "Open menu"}
          onClick={() => setOpen((v) => !v)}
          className={cn(
            "pointer-events-auto flex h-10 w-10 items-center justify-center border transition-colors",
            dark ? "border-white/60 text-white" : "border-foreground/30 text-foreground"
          )}
        >
          {open ? <X size={16} /> : <Menu size={16} />}
        </button>
      </div>

      {open && (
        <nav className="fixed inset-0 top-[73px] overflow-y-auto bg-background px-8 py-10 md:px-16">
          <ul className="space-y-5">
            {NAV_LINKS.map((link) => (
              <li key={link.label}>
                <Link
                  to={link.to}
                  onClick={() => setOpen(false)}
                  className={cn(
                    "block text-foreground/55 hover:text-foreground transition-colors",
                    link.indent ? "pl-4 text-base" : "text-lg"
                  )}
                >
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>

          <div className="mt-10 flex flex-col gap-4 border-t border-border pt-8">
            {portals.map(({ label, signin }) => (
              <a key={label} href={signin} className="text-lg text-foreground/70 hover:text-foreground">
                {label} Login
              </a>
            ))}
          </div>
        </nav>
      )}
    </header>
  );
}
