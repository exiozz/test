import Link from "next/link";
import { cn } from "@/lib/cn";

type Variante = "plein" | "contour";

export function BoutonLien({
  href,
  children,
  variante = "plein",
  className,
}: {
  href: string;
  children: React.ReactNode;
  variante?: Variante;
  className?: string;
}) {
  const classes = cn("bouton", `bouton-${variante}`, className);
  const externe = /^(https?:|mailto:|tel:)/.test(href);
  if (externe) {
    return (
      <a href={href} className={classes}>
        {children}
      </a>
    );
  }
  return (
    <Link href={href} className={classes}>
      {children}
    </Link>
  );
}

export function Bouton({
  children,
  variante = "plein",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante }) {
  return (
    <button
      {...props}
      className={cn("bouton", `bouton-${variante}`, "disabled:opacity-60 disabled:hover:translate-y-0", className)}
    >
      {children}
    </button>
  );
}
