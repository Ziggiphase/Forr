import Link from "next/link";

// Small building blocks for the public site. Look and feel: Site Blueprint, section 1.

export function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-6xl px-4 sm:px-6 ${className}`}>{children}</div>;
}

export function Section({
  children,
  tone = "white",
  className = "",
  id,
}: {
  children: React.ReactNode;
  tone?: "white" | "warm" | "sky" | "ink";
  className?: string;
  id?: string;
}) {
  const tones = { white: "bg-white", warm: "bg-warm", sky: "bg-sky-tint/50", ink: "bg-ink text-white" };
  return (
    <section id={id} className={`${tones[tone]} py-16 sm:py-24 ${className}`}>
      <Container>{children}</Container>
    </section>
  );
}

export function Eyebrow({ children }: { children: React.ReactNode }) {
  return <p className="text-sm font-semibold uppercase tracking-wide text-coral">{children}</p>;
}

/** Large marketing headline in the serif display face. */
export function Display({ children, as: Tag = "h2", className = "" }: { children: React.ReactNode; as?: "h1" | "h2"; className?: string }) {
  const size = Tag === "h1" ? "text-5xl sm:text-6xl lg:text-7xl" : "text-4xl sm:text-5xl";
  return <Tag className={`font-serif leading-[1.05] tracking-tight ${size} ${className}`}>{children}</Tag>;
}

export function Lead({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <p className={`text-lg leading-relaxed text-slate sm:text-xl ${className}`}>{children}</p>;
}

export function ButtonLink({
  href,
  children,
  variant = "primary",
  className = "",
}: {
  href: string;
  children: React.ReactNode;
  variant?: "primary" | "secondary" | "light";
  className?: string;
}) {
  const styles = {
    primary: "bg-coral text-white hover:bg-coral-hover",
    secondary: "border border-line bg-white text-ink hover:border-ink",
    light: "bg-white text-ink hover:bg-warm",
  };
  return (
    <Link
      href={href}
      className={`inline-flex items-center justify-center rounded-lg px-5 py-3 text-sm font-semibold transition-colors ${styles[variant]} ${className}`}
    >
      {children}
    </Link>
  );
}

/** Closing call to action used at the bottom of most public pages: one clear action. */
export function CtaBand({
  title = "Let your shop answer every chat",
  text = "Start free with 50 conversations a month. No card needed.",
  href = "/signup",
  label = "Start free trial",
}: {
  title?: string;
  text?: string;
  href?: string;
  label?: string;
}) {
  return (
    <Section tone="ink">
      <div className="flex flex-col items-start gap-6 md:flex-row md:items-center md:justify-between">
        <div>
          <Display className="text-white">{title}</Display>
          <p className="mt-3 text-lg text-white/75">{text}</p>
        </div>
        <ButtonLink href={href} className="shrink-0">
          {label}
        </ButtonLink>
      </div>
    </Section>
  );
}
