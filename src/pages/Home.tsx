import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { Hero } from "@/components/Hero";
import { StatsStrip } from "@/components/StatsStrip";
import { PortalShowcase } from "@/components/PortalShowcase";
import { ProjectTypeGallery } from "@/components/ProjectTypeGallery";

export default function Home() {
  return (
    <>
      <Navbar transparent />
      <main>
        <Hero />
        <ProjectTypeGallery />
        <StatsStrip />
        <PortalShowcase />
      </main>
      <Footer />
    </>
  );
}
