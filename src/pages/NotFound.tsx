import { Link } from "react-router-dom";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";

export default function NotFound() {
  return (
    <>
      <Navbar />
      <main className="flex min-h-[70vh] flex-col items-center justify-center pt-24 text-center">
        <p className="font-serif text-6xl italic">404</p>
        <p className="mt-4 text-muted-foreground">This page wandered off-site.</p>
        <Link to="/" className="mt-6 text-sm underline underline-offset-4 hover:text-accent">
          Back to Home
        </Link>
      </main>
      <Footer />
    </>
  );
}
