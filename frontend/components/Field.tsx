import type { InputHTMLAttributes } from "react";

const inputClass =
  "mt-1.5 block w-full rounded-md border border-rule bg-surface px-3 py-2 text-[15px] " +
  "placeholder:text-muted/70 focus:border-running focus:outline-none";

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
}

export function Field({ label, hint, id, ...props }: FieldProps) {
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      {hint && <p className="text-sm text-muted">{hint}</p>}
      <input id={id} className={inputClass} {...props} />
    </div>
  );
}

export { inputClass };
