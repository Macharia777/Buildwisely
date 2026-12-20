import { Facebook, Instagram, Linkedin, MessageCircle } from "lucide-react";

export function Footer() {
  return (
    <>
      <figure className="container border-t border-border py-16 text-center md:py-20">
        <blockquote className="font-serif text-2xl italic leading-snug text-balance md:text-3xl">
          “When the righteous prosper, the city rejoices.”
        </blockquote>
        <figcaption className="mt-4 text-sm text-muted-foreground">Proverbs 11:10</figcaption>
      </figure>
      <footer className="bg-foreground text-background">
        <div className="container grid gap-12 py-24 md:grid-cols-3">
          <div>
            <p className="text-lg font-semibold tracking-widest-xl">
              BUILD<span className="font-normal opacity-70">WISELY</span>
            </p>
            <p className="mt-6 max-w-xs text-sm leading-relaxed text-background/70">
              One connected workspace for clients, architects, and project managers —
              from first site visit to final handover.
            </p>
          </div>

          <div>
            <p className="text-xs uppercase tracking-widest-xl text-background/60">Contact Us</p>
            <div className="mt-3 h-px w-10 bg-background/30" />
            <div className="mt-6 space-y-2 text-sm text-background/80">
              <p>BuildWisely HQ</p>
              <p>+254 700 775 686</p>
              <p>gacheruarchibald@gmail.com</p>
              <p>Nairobi — Kenya</p>
            </div>
          </div>

          <div>
            <p className="text-xs uppercase tracking-widest-xl text-background/60">Follow</p>
            <div className="mt-3 h-px w-10 bg-background/30" />
            <div className="mt-6 flex gap-3">
              {[Instagram, Facebook, Linkedin, MessageCircle].map((Icon, i) => (
                <a
                  key={i}
                  href="#"
                  className="flex h-10 w-10 items-center justify-center rounded-full border border-background/30 text-background/80 hover:border-background hover:text-background"
                >
                  <Icon size={16} />
                </a>
              ))}
            </div>
          </div>
        </div>
        <div className="border-t border-background/15 py-6 text-center text-xs text-background/50">
          © {new Date().getFullYear()} BuildWisely. All rights reserved.
        </div>
      </footer>
    </>
  );
}
