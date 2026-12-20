import { useState } from "react";
import { cn } from "@/lib/utils";

interface Testimonial {
  name: string;
  role: string;
  quote: string;
}

const TESTIMONIALS: Testimonial[] = [
  {
    name: "Jane Wambui",
    role: "Client — Nairobi Residence",
    quote:
      "I could see every shilling of my budget move through approval without a single site visit. BuildWisely turned a stressful build into something I actually trusted.",
  },
  {
    name: "Daniel Otieno",
    role: "Architect — Coastal Developments",
    quote:
      "Design reviews that used to live in scattered email threads now happen in one place, with the client and project manager seeing the same version at the same time.",
  },
  {
    name: "Grace Mutiso",
    role: "Project Manager — Mutiso Builders",
    quote:
      "Running four sites at once used to mean four spreadsheets. Now phases, contractors, and safety records live in one console, and nothing falls through the cracks.",
  },
  {
    name: "Samuel Kiprotich",
    role: "Client — Eldoret Family Home",
    quote:
      "The phase-by-phase breakdown meant I understood exactly what I was paying for before I approved a single invoice.",
  },
  {
    name: "Amina Hassan",
    role: "Admin — Horizon Construction Group",
    quote:
      "Audit-ready reporting across every project in the portfolio, without chasing a single project manager for a status update.",
  },
];

export function Testimonials() {
  const [active, setActive] = useState(0);
  const current = TESTIMONIALS[active];

  return (
    <section className="py-24 md:py-32">
      <div className="container">
        <h2 className="text-4xl md:text-5xl">They build with us.</h2>

        <div className="mt-16 grid gap-10 md:grid-cols-[240px_1fr]">
          <div className="flex flex-row gap-4 overflow-x-auto border-b border-border pb-4 md:flex-col md:gap-1 md:border-b-0 md:border-r md:pb-0 md:pr-8">
            {TESTIMONIALS.map((t, i) => (
              <button
                key={t.name}
                onClick={() => setActive(i)}
                className={cn(
                  "whitespace-nowrap py-2 text-left text-sm transition-colors md:whitespace-normal",
                  i === active
                    ? "text-foreground border-b-2 border-foreground md:border-b-0 md:border-l-2 md:pl-4"
                    : "text-muted-foreground hover:text-foreground md:pl-4 md:border-l-2 md:border-transparent"
                )}
              >
                {t.name}
              </button>
            ))}
          </div>

          <div key={current.name} className="relative animate-fade-in">
            <span className="font-serif text-6xl leading-none text-muted-foreground/40">
              &ldquo;
            </span>
            <p className="mt-2 max-w-xl text-2xl leading-relaxed text-foreground md:text-3xl">
              {current.quote}
            </p>
            <div className="mt-8 h-px w-12 bg-border" />
            <p className="mt-4 font-serif text-lg">— {current.name}</p>
            <p className="text-xs tracking-[0.18em] text-muted-foreground">{current.role}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
