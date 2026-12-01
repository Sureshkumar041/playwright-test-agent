import NewRunForm from "@/components/NewRunForm";

export default function NewRunPage() {
  return (
    <div className="max-w-xl">
      <h1 className="text-[28px] font-semibold leading-tight tracking-tight">New test</h1>
      <p className="mt-2 text-muted">
        Describe what to check. The agent reads the page, plans the steps, writes a Playwright
        test and runs it.
      </p>
      <NewRunForm />
    </div>
  );
}
