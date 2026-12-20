export default function App() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-16">
      <div className="w-full max-w-xl border border-stone-200 bg-white p-10 shadow-xs">
        <p className="font-mono text-xs tracking-widest text-stone-500 uppercase">
          Yasuken1986 / Project-Alice-SDV-SDI
        </p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-stone-950">
          Project Alice SDV-SDI
        </h1>
        <p className="mt-4 text-sm leading-relaxed text-stone-600">
          The imported repository currently contains only a{' '}
          <code className="rounded bg-stone-100 px-1.5 py-0.5 font-mono text-xs text-stone-800">
            README.md
          </code>{' '}
          file with no application source code or configuration. A minimal web
          server is now running so the workspace can start cleanly.
        </p>
        <div className="mt-8 border-t border-stone-200 pt-6">
          <h2 className="text-xs font-medium tracking-wider text-stone-500 uppercase">
            Next Steps
          </h2>
          <ul className="mt-3 space-y-2 text-sm text-stone-700">
            <li>
              Re-import from the branch containing the project&apos;s source
              files, or push the code to the default branch.
            </li>
            <li>
              Or describe what Project Alice SDV-SDI should do to build it from
              scratch here.
            </li>
          </ul>
        </div>
      </div>
    </main>
  );
}
