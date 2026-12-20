import { Compass, Lightbulb, Layers } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Testimonials } from "@/components/Testimonials";
import { SectionEyebrow } from "@/components/SectionEyebrow";
import montageBanner from "@/assets/montage-banner.webp";

const PILLARS = [
  {
    icon: Compass,
    title: "Client Transparency",
    description:
      "Every budget line, phase update, and approval is visible to the client the moment it happens — no waiting on a phone call for a status update.",
  },
  {
    icon: Lightbulb,
    title: "Project Oversight",
    description:
      "Managers run contractors, procurement, safety, and schedules from one console, across as many active sites as the team can handle.",
  },
  {
    icon: Layers,
    title: "Role-Based Collaboration",
    description:
      "Clients, architects, managers, and admins each get a workspace shaped around what they actually need to do — nothing more, nothing hidden.",
  },
];

export default function About() {
  return (
    <>
      <Navbar />
      <main className="pt-28">
        <section className="container py-20 md:py-28">
          <SectionEyebrow label="About Us" />
          <h1 className="mt-6 max-w-4xl text-3xl leading-tight text-balance md:text-5xl">
            In a world where honesty is such a beautiful virtue, it is
            unfortunate how often we find ourselves questioning it.
          </h1>
          <div className="mt-10 max-w-2xl space-y-6 leading-relaxed text-muted-foreground">
            <p>
              For many, building a home is the fulfilment of a lifelong dream.
              It represents years of hard work, countless sacrifices, sleepless
              nights and the hope of a better future. Yet, far too many people
              have watched those dreams crumble at the hands of dishonest
              contractors, fraudsters and, sometimes, the very friends and
              relatives they trusted most.
            </p>
            <p className="text-xl text-foreground">
              BuildWisely was born out of a desire to change that.
            </p>
            <p>
              We believe that everyone deserves to build with confidence,
              regardless of where they are in the world. Our mission is to bring
              honesty, transparency and accountability to every stage of
              construction.
            </p>
            <p>
              Through BuildWisely, you can monitor the progress of your
              construction, track expenditure, manage your budget and stay
              informed about what is happening on-site. Should you need someone
              to oversee your project, we can also provide you with one of our
              own project managers.
            </p>
            <p>
              We understand that behind every brick is a sacrifice, behind every
              payment is hard-earned money, and behind every construction
              project is a dream worth protecting.
            </p>
            <p>You have worked too hard to leave your dream to chance.</p>
            <p className="text-xl text-foreground">
              And the best thing we can help you do is build wisely.
            </p>
          </div>
        </section>

        <section className="container pb-24 md:pb-32">
          <div className="grid items-center gap-14 md:grid-cols-2 md:gap-20">
            <div>
              <div className="flex items-center gap-3">
                <span className="h-px w-10 bg-foreground/30" />
                <span className="text-xs tracking-[0.18em] text-muted-foreground">
                  From Drawing to Delivery
                </span>
              </div>
              <h2 className="mt-5 text-3xl leading-snug md:text-4xl">
                Every project starts with drawings like these.
              </h2>
              <p className="mt-5 max-w-md leading-relaxed text-muted-foreground">
                Elevations, sections, and scale studies — attached directly to
                the project and kept in sync as the design evolves, so the
                version everyone reviews is always the current one.
              </p>
            </div>
            <img
              src={montageBanner}
              alt="Architectural elevation, section, and scale study of a modern home"
              className="w-full"
            />
          </div>
        </section>

        <section className="border-y border-border py-24 md:py-32">
          <div className="container grid gap-16 md:grid-cols-3">
            {PILLARS.map((pillar) => (
              <div key={pillar.title}>
                <pillar.icon size={28} strokeWidth={1} className="text-foreground" />
                <h3 className="mt-6 text-2xl">{pillar.title}</h3>
                <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                  {pillar.description}
                </p>
              </div>
            ))}
          </div>
        </section>

        <Testimonials />
      </main>
      <Footer />
    </>
  );
}
