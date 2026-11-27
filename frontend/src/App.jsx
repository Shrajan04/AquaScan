import ScanPage from "./pages/ScanPage"

export default function App() {
  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">

      {/* Header */}
      <header className="bg-gray-900 border-b border-gray-800">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-xl">🔬</span>
            <div>
              <h1 className="text-sm font-semibold text-white tracking-wide">
                AquaScan
              </h1>
              <p className="text-xs text-gray-500">
                Deep Learning Based Water Sample Analysis
              </p>
            </div>
          </div>
          <span className="text-xs text-gray-600 border border-gray-700
                           px-2 py-1 rounded text-mono">
           
          </span>
        </div>
      </header>

      {/* Page Content */}
      <main className="max-w-5xl mx-auto px-6 py-8">
        <ScanPage />
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-900 py-4 text-center
                         text-xs text-gray-700">
        Microplastic Detection and
        Human Health Risk Analysis Using Deep Learning
      </footer>

    </div>
  )
}