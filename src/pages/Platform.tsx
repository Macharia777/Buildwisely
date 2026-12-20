import { Wallet, FileText, Images, MessageSquare, BarChart3, ShieldCheck } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { SectionEyebrow } from "@/components/SectionEyebrow";
import familyHomeBoard from "@/assets/family-home-board.webp";

const FEATURES = [
  { icon: Wallet, title: "Budget & Approvals", description: "Submit, review, and approve budgets with a full revision trail." },
  { icon: FileText, title: "Document Management", description: "Drawings, contracts, and reports organised by project and phase." },
  { icon: Images, title: "Site Media & Diary", description: "Daily site diary entries and photo logs, tied to the active phase." },
  { icon: MessageSquare, title: "Messaging & Tasks", description: "Keep conversations and action items attached to the project, not a phone thread." },
  { icon: BarChart3, title: "Reports & Analytics", description: "Progress, cost, and completion reporting generated from live project data." },
  { icon: ShieldCheck, title: "Quality & Safety", description: "Quality checks and safety records logged against every phase, audit-ready." },
];

export default function Platform() {
  return (
    <>
      <Navbar />
      <main className="pt-24">
        <section className="relative flex h-[40vh] min-h-[320px] items-end bg-foreground text-background">
          <div className="container pb-16">
            <SectionEyebrow label="The Platform" className="[&_span:last-child]:text-background/60" />
            <h1 className="mt-5 text-4xl md:text-5xl">
              Everything a build needs, in one workspace.
            </h1>
          </div>
        </section>

        <section className="container py-24 md:py-32">
          <div className="grid gap-px overflow-hidden border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((feature) => (
              <div key={feature.title} className="bg-background p-10">
                <feature.icon size={26} strokeWidth={1} className="text-foreground" />
                <h3 className="mt-6 text-xl">{feature.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{feature.description}</p>
                <p className="mt-5 text-[11px] tracking-[0.18em] text-muted-foreground/70">
                  BuildWisely Platform
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="border-t border-border py-24 md:py-32">
          <div className="container grid gap-12 md:grid-cols-2 md:items-center">
            <div>
              <SectionEyebrow label="Document Management" />
              <h2 className="mt-5 text-3xl leading-tight text-balance md:text-4xl">
                Elevations, sections, and floor plans — versioned, not emailed.
              </h2>
              <p className="mt-5 max-w-md leading-relaxed text-muted-foreground">
                Architects attach drawing sets directly to the project phase
                they belong to. Clients and managers always review the
                current version, with every prior revision kept on record.
              </p>
            </div>
            <img
              src={familyHomeBoard}
              alt="Sample architectural drawing set: elevations, section, and floor plans"
              className="w-full border border-border"
            />
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
