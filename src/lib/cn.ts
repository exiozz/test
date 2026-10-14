type Classe = string | number | false | null | undefined;

export function cn(...parts: Classe[]): string {
  return parts.filter((p): p is string => typeof p === "string" && p.length > 0).join(" ");
}
