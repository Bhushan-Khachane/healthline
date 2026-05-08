import Link from "next/link";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="z-10 max-w-5xl w-full items-center justify-between font-mono text-sm lg:flex">
        <h1 className="text-4xl font-bold text-primary">HealthLine</h1>
        <p className="text-lg text-muted-foreground mt-4">
          India's AI Health Assistant on WhatsApp
        </p>
      </div>

      <div className="mt-12 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Link
          href="/dashboard"
          className="group rounded-lg border px-5 py-4 transition-colors hover:border-primary"
        >
          <h2 className="mb-3 text-2xl font-semibold">
            Provider Dashboard{" "}
            <span className="inline-block transition-transform group-hover:translate-x-1">
              -&gt;
            </span>
          </h2>
          <p className="m-0 max-w-[30ch] text-sm opacity-50">
            Manage appointments, patients, and analytics
          </p>
        </Link>

        <div className="rounded-lg border px-5 py-4">
          <h2 className="mb-3 text-2xl font-semibold">WhatsApp Bot</h2>
          <p className="m-0 max-w-[30ch] text-sm opacity-50">
            Patients can message your WhatsApp number for health assistance
          </p>
        </div>
      </div>
    </main>
  );
}
