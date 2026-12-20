import { BedDouble, Bath, Car, Maximize } from "lucide-react";
import { SectionEyebrow } from "@/components/SectionEyebrow";
import { cn } from "@/lib/utils";
import apartmentsPhoto from "@/assets/apartments-photo.webp";
import townhousePhoto from "@/assets/townhouse-photo.webp";
import bungalowPhoto from "@/assets/bungalow-photo.webp";
import familyHomePhoto from "@/assets/family-home-photo.webp";

interface ProjectType {
  photo: string;
  code: string;
  title: string;
  description: string;
  details: { icon: typeof BedDouble; label: string }[];
}

const PROJECT_TYPES: ProjectType[] = [
  {
    photo: apartmentsPhoto,
    code: "BOUTIQUE APARTMENTS",
    title: "Modern multi-family living",
    description:
      "Thoughtful design, comfort and style, with budgets and phases tracked across every unit from one dashboard.",
    details: [
      { icon: BedDouble, label: "1–3 Bedrooms" },
      { icon: Bath, label: "Shared Facilities" },
      { icon: Car, label: "Basement Parking" },
      { icon: Maximize, label: "760 m² GFA" },
    ],
  },
  {
    photo: townhousePhoto,
    code: "CONTEMPORARY TOWNHOUSE",
    title: "Urban elegance, functional design",
    description:
      "A stylish residence managed with the same clarity as any larger build — client, architect, and manager, aligned throughout.",
    details: [
      { icon: BedDouble, label: "3 Bedrooms" },
      { icon: Bath, label: "3 Bathrooms" },
      { icon: Car, label: "2 Car Parking" },
      { icon: Maximize, label: "198 m²" },
    ],
  },
  {
    photo: bungalowPhoto,
    code: "LUXURY BUNGALOW",
    title: "Spacious single-level living",
    description:
      "Timeless comfort and refined style, with every finish and approval documented from site visit to handover.",
    details: [
      { icon: BedDouble, label: "3 Bedrooms" },
      { icon: Bath, label: "3 Bathrooms" },
      { icon: Car, label: "2 Car Parking" },
      { icon: Maximize, label: "210 m²" },
    ],
  },
  {
    photo: familyHomePhoto,
    code: "MODERN FAMILY HOME",
    title: "Comfort, space and natural light",
    description:
      "A contemporary home built with full visibility into cost and progress, for the family funding it.",
    details: [
      { icon: BedDouble, label: "4 Bedrooms" },
      { icon: Bath, label: "4 Bathrooms" },
      { icon: Car, label: "2 Car Parking" },
      { icon: Maximize, label: "284 m²" },
    ],
  },
];

export function ProjectTypeGallery() {
  return (
    <section className="py-28 md:py-40">
      <div className="container">
        <SectionEyebrow label="Real Estate" />
        <h2 className="mt-6 max-w-xl text-4xl leading-tight text-balance md:text-5xl">
          Every build type, tracked the same clear way.
        </h2>
      </div>

      <div className="container mt-20 space-y-28 md:space-y-36">
        {PROJECT_TYPES.map((type, i) => (
          <article
            key={type.title}
            className={cn("grid items-center gap-12 md:grid-cols-2 md:gap-16", i % 2 === 1 && "md:[&>*:first-child]:order-2")}
          >
            <img
              src={type.photo}
              alt={type.title}
              width={985}
              height={520}
              loading="lazy"
              className="w-full"
            />

            <div>
              <div className="flex items-center gap-3">
                <span className="h-px w-10 bg-foreground/30" />
                <span className="text-xs tracking-[0.18em] text-muted-foreground">{type.code}</span>
              </div>
              <h3 className="mt-5 text-2xl leading-snug md:text-3xl">{type.title}</h3>
              <p className="mt-4 leading-relaxed text-muted-foreground">{type.description}</p>

              <ul className="mt-8 grid grid-cols-2 gap-y-3 border-t border-border pt-6">
                {type.details.map((detail) => (
                  <li
                    key={detail.label}
                    className="flex items-center gap-2 text-xs text-muted-foreground"
                  >
                    <detail.icon size={15} strokeWidth={1.25} className="text-foreground" />
                    {detail.label}
                  </li>
                ))}
              </ul>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
