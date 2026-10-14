import { cn } from "@/lib/cn";

export function Conteneur({
  children,
  className,
  large = false,
}: {
  children: React.ReactNode;
  className?: string;
  large?: boolean;
}) {
  return (
    <div
      className={cn(
        "mx-auto w-full px-5 sm:px-8 lg:px-12",
        large ? "max-w-[1800px]" : "max-w-[1440px]",
        className,
      )}
    >
      {children}
    </div>
  );
}
