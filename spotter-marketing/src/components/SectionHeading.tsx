interface SectionHeadingProps {
  eyebrow?: string;
  title: string;
  description?: string;
  align?: "left" | "center";
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  align = "center",
}: SectionHeadingProps) {
  const alignment =
    align === "center" ? "text-center mx-auto max-w-2xl" : "text-left max-w-2xl";

  return (
    <div className={alignment}>
      {eyebrow && (
        <p className="inline-flex items-center gap-2 rounded-full bg-[#D7F8E5] px-3 py-1 text-[11px] font-bold uppercase tracking-widest text-[#063F36] mb-3.5">
          {eyebrow}
        </p>
      )}
      <h2 className="font-display text-3xl font-bold tracking-tight text-[#102F2B] sm:text-4xl">
        {title}
      </h2>
      {description && (
        <p className="mt-4 text-base leading-relaxed text-[#64736F] sm:text-lg">
          {description}
        </p>
      )}
    </div>
  );
}
