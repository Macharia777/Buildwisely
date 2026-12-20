import { useState, type FormEvent } from "react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { SectionEyebrow } from "@/components/SectionEyebrow";
import { Button } from "@/components/Button";
import { portals } from "@/lib/env";

export default function Consultation() {
  const [submitted, setSubmitted] = useState(false);

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitted(true);
  }

  return (
    <>
      <Navbar />
      <main className="pt-28">
        <div className="container grid gap-16 pb-24 pt-8 md:grid-cols-2 md:pb-32">
          <div>
            <SectionEyebrow label="Consultation" />
            <h1 className="mt-6 text-4xl leading-tight text-balance md:text-5xl">
              Let's see if BuildWisely fits your build.
            </h1>
            <p className="mt-6 max-w-md leading-relaxed text-muted-foreground">
              Tell us about your project and we'll set up a short walkthrough
              of the client, architect, and manager portals — tailored to how
              your team already works.
            </p>

            <div className="mt-10 space-y-3 border-t border-border pt-6">
              <p className="text-xs tracking-[0.18em] text-muted-foreground">
                Already using BuildWisely?
              </p>
              <div className="flex flex-wrap gap-4">
                {portals.map(({ label, signin }) => (
                  <a key={label} href={signin} className="text-sm underline underline-offset-4 hover:text-foreground/60">
                    {label} Login
                  </a>
                ))}
              </div>
            </div>
          </div>

          <div className="border border-border bg-card p-8 md:p-10">
            {submitted ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <p className="font-serif text-2xl">Thank you.</p>
                <p className="mt-2 max-w-xs text-sm text-muted-foreground">
                  We'll be in touch within one business day to schedule your walkthrough.
                </p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-5">
                <Field label="Full name" id="name" />
                <Field label="Email" id="email" type="email" />
                <Field label="Organisation" id="org" />
                <div>
                  <label htmlFor="message" className="text-xs uppercase tracking-widest-xl text-muted-foreground">
                    Tell us about the project
                  </label>
                  <textarea
                    id="message"
                    rows={4}
                    required
                    className="mt-2 w-full border border-border bg-background px-3 py-2 text-sm outline-none focus:border-foreground"
                  />
                </div>
                <Button type="submit" className="w-full">
                  Request a Walkthrough
                </Button>
              </form>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}

function Field({ label, id, type = "text" }: { label: string; id: string; type?: string }) {
  return (
    <div>
      <label htmlFor={id} className="text-xs uppercase tracking-widest-xl text-muted-foreground">
        {label}
      </label>
      <input
        id={id}
        type={type}
        required
        className="mt-2 w-full border border-border bg-background px-3 py-2 text-sm outline-none focus:border-foreground"
      />
    </div>
  );
}
