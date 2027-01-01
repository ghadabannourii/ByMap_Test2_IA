import type { ReactNode } from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
export function StyledSelect({
  value,
  onChange,
  options,
  label,
  placeholder = "Sélectionner",
  allowAll = false,
}: {
  value: string;
  onChange: (value: string) => void;
  options: string[];
  label: string;
  placeholder?: string;
  allowAll?: boolean;
}) {
  return (
    <Select
      value={value || (allowAll ? "all" : "")}
      onValueChange={(v) => onChange(v === "all" ? "" : v)}
    >
      <SelectTrigger aria-label={label} className="h-[45px] w-full rounded-lg bg-card text-xs">
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        {allowAll && <SelectItem value="all">{placeholder}</SelectItem>}
        {options.map((o) => (
          <SelectItem key={o} value={o}>
            {o}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
export function FieldLabel({
  children,
  required,
  htmlFor,
}: {
  children: ReactNode;
  required?: boolean;
  htmlFor?: string;
}) {
  return (
    <label htmlFor={htmlFor} className="mb-2 block text-xs font-medium">
      {children}
      {required && <span className="ml-1 text-terracotta">*</span>}
    </label>
  );
}
