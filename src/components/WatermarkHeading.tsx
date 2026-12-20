export function WatermarkHeading({ watermark, title }: { watermark: string; title: string }) {
  return (
    <div className="relative py-10 text-center">
      <span
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 select-none font-serif text-[22vw] leading-none text-muted/70 md:text-[9rem]"
      >
        {watermark}
      </span>
      <h1 className="relative font-serif text-4xl md:text-5xl">{title}</h1>
    </div>
  );
}
