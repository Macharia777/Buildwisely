import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { WatermarkHeading } from "@/components/WatermarkHeading";
import { Button } from "@/components/Button";
import { client } from "@/lib/env";

const PHASES = [
  {
    title: "Onboarding Call",
    body: [
      "We start with a short onboarding call to understand your project — its scope, the people involved, and how your team currently tracks budgets and progress. This sets the shape of your workspace before anyone logs in.",
      "From there, we provision your BuildWisely workspace and invite your client, architect, and project manager, each into the portal built for their role. No generic dashboard, no extra training required.",
    ],
  },
  {
    title: "Workspace Setup",
    body: [
      "Your project is configured with its phases, initial budget, and document structure. Managers submit the initial budget for approval, and clients review and approve directly inside their portal, with every change logged.",
      "Architects attach drawings and design packages to the relevant phase, so reviews happen against the current version, not an email attachment from three weeks ago.",
    ],
  },
  {
    title: "Active Build Management",
    body: [
      "As the build progresses, phases move forward, contractors and procurement are tracked, and site diary entries, media, and quality or safety records accumulate against the project automatically.",
      "Everyone sees the same completion percentage, the same budget position, and the same open tasks — reducing the back-and-forth that normally eats into a project manager's week.",
    ],
  },
  {
    title: "Handover & Support",
    body: [
      "At completion, the full project record — approvals, documents, phase history, and budget reconciliation — is already assembled, ready to hand to the client as a single audit trail.",
      "BuildWisely stays available afterward for warranty-period issues, documentation lookups, and reporting, so the relationship doesn't end the moment the keys change hands.",
    ],
  },
];

export default function HowItWorks() {
  return (
    <>
      <Navbar />
      <main className="pt-24">
        <WatermarkHeading watermark="PROCESS" title="How we work with clients." />

        <div className="container max-w-2xl space-y-28 py-16 pb-32 text-center">
          {PHASES.map((phase) => (
            <section key={phase.title}>
              <h2 className="font-serif text-3xl md:text-4xl">{phase.title}</h2>
              {phase.body.map((paragraph, j) => (
                <p key={j} className="mt-5 leading-relaxed text-muted-foreground">
                  {paragraph}
                </p>
              ))}
            </section>
          ))}

          <div className="border-t border-border pt-16">
            <p className="text-muted-foreground">Ready to see it on your own project?</p>
            <Button as="a" href={client.signup} className="mt-6">
              Start Your Workspace
            </Button>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
