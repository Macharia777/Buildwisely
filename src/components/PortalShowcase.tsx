import { client, architect, manager } from "@/lib/env";
import { cn } from "@/lib/utils";
import bungalowPhoto from "@/assets/bungalow-photo.webp";
import townhousePhoto from "@/assets/townhouse-photo.webp";
import architectDrawings from "@/assets/architect-drawings.webp";
import adminDrawings from "@/assets/admin-drawings.webp";

interface Portal {
  photo: { src: string; width: number; height: number };
  code: string;
  title: string;
  description: string;
  href?: string;
  ctaLabel: string;
}

const PORTALS: Portal[] = [
  {
    photo: { src: bungalowPhoto, width: 985, height: 520 },
    code: "CLIENT PORTAL",
    title: "Your Build, in Full View",
    description:
      "Track budget approvals, phase progress, documents, and site media from one dashboard. See exactly where your project stands, in real time, without chasing anyone by phone.",
    href: client.signup,
    ctaLabel: "Register as a Client",
  },
  {
    photo: { src: architectDrawings, width: 1055, height: 1060 },
    code: "ARCHITECT WORKSPACE",
    title: "Design Without Friction",
    description:
      "Submit design reviews, manage drawings, and collaborate with project managers and clients on phase sign-offs, inside a workspace built around a live build.",
    href: architect.signup,
    ctaLabel: "Register as an Architect",
  },
  {
    photo: { src: townhousePhoto, width: 985, height: 520 },
    code: "CONSTRUCTION MANAGER CONSOLE",
    title: "Every Phase, Accounted For",
    description:
      "Coordinate contractors, budgets, procurement, and safety records across every active site — built for teams running more than one project at a time.",
    href: manager.signup,
    ctaLabel: "Register as a Construction Manager",
  },
  {
    photo: { src: adminDrawings, width: 1055, height: 1060 },
    code: "ADMIN OVERSIGHT",
    title: "The Whole Portfolio, One Screen",
    description:
      "Oversee every project, user, and approval across the organisation, with audit-ready reporting built in from day one.",
    ctaLabel: "Available to project teams",
  },
];

function PortalDetails({ portal, reverse }: { portal: Portal; reverse: boolean }) {
  const Container = portal.href ? "a" : "div";
  return (
    <Container
      href={portal.href}
      aria-label={portal.href ? portal.ctaLabel : undefined}
      className={cn(
        "grid items-center gap-12 md:grid-cols-2 md:gap-16",
        reverse && "md:[&>*:first-child]:order-2",
        portal.href && "group touch-manipulation focus-visible:outline focus-visible:outline-offset-8 focus-visible:outline-foreground"
      )}
    >
      <img {...portal.photo} alt={portal.title} loading="lazy" className="w-full" />
      <div>
        <div className="flex items-center gap-3">
          <span className="h-px w-10 bg-foreground/30" />
          <span className="text-xs tracking-[0.18em] text-muted-foreground">{portal.code}</span>
        </div>
        <h3 className="mt-5 text-2xl leading-snug md:text-3xl">{portal.title}</h3>
        <p className="mt-4 leading-relaxed text-muted-foreground">{portal.description}</p>
        <p
          className={cn(
            "mt-6 text-xs uppercase tracking-widest-xl",
            portal.href
              ? "text-foreground underline underline-offset-4 group-hover:decoration-2"
              : "text-muted-foreground/70"
          )}
        >
          {portal.ctaLabel}
        </p>
      </div>
    </Container>
  );
}

export function PortalShowcase() {
  return (
    <section className="border-t border-border py-28 md:py-40">
      <div className="container space-y-28 md:space-y-36">
        {PORTALS.map((portal, i) => (
          <article key={portal.code}>
            <PortalDetails portal={portal} reverse={i % 2 === 1} />
          </article>
        ))}
      </div>
    </section>
  );
}
