// 
import { useState, useRef } from "react"
import axios from "axios"

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from "recharts"


const API = "http://localhost:8000/api"


// ============================================================
// PARTICLE CLASS COLORS
// ============================================================

const CLASS_COLORS = {
  fiber: "#38bdf8",
  film: "#4ade80",
  fragment: "#fbbf24",
  pallet: "#f87171",
}


// ============================================================
// MAIN PAGE
// ============================================================

export default function ScanPage() {

  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)

  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const [cameraOn, setCameraOn] = useState(false)
  const [cameraStatus, setCameraStatus] = useState("")

  const fileInputRef = useRef()


  // ============================================================
  // FILE SELECTION
  // ============================================================

  function handleFileChange(e) {

    const file = e.target.files[0]

    if (!file) return

    setSelectedFile(file)

    setPreviewUrl(
      URL.createObjectURL(file)
    )

    setResult(null)
    setError(null)
  }


  // ============================================================
  // DRAG AND DROP
  // ============================================================

  function handleDrop(e) {

    e.preventDefault()

    const file = e.dataTransfer.files[0]

    if (!file) return

    setSelectedFile(file)

    setPreviewUrl(
      URL.createObjectURL(file)
    )

    setResult(null)
    setError(null)
  }


  // ============================================================
  // ANALYZE UPLOADED IMAGE
  // ============================================================

  async function handleAnalyze() {

    if (!selectedFile) return

    setLoading(true)
    setError(null)
    setResult(null)

    try {

      const form = new FormData()

      form.append(
        "file",
        selectedFile
      )

      const res = await axios.post(
        `${API}/detect`,
        form,
        {
          headers: {
            "Content-Type":
              "multipart/form-data"
          }
        }
      )

      setResult(res.data)

    } catch (err) {

      const d =
        err.response?.data?.detail

      setError(
        typeof d === "object"
          ? d.message ||
            JSON.stringify(d)
          : d ||
            "Request failed. Check that the backend is running on port 8000."
      )

    } finally {

      setLoading(false)

    }
  }


  // ============================================================
  // START CAMERA
  // ============================================================

  async function startCamera() {

    try {

      const res = await axios.get(
        `${API}/camera/start`
      )

      if (res.data.success) {

        setCameraOn(true)

        setCameraStatus(
          res.data.message
        )

      } else {

        setCameraStatus(
          "Error: " +
          res.data.message
        )

      }

    } catch {

      setCameraStatus(
        "Backend unreachable."
      )

    }
  }


  // ============================================================
  // STOP CAMERA
  // ============================================================

  async function stopCamera() {

    try {

      await axios.get(
        `${API}/camera/stop`
      )

    } catch {}

    setCameraOn(false)
    setCameraStatus("")
  }


  // ============================================================
  // CAPTURE AND ANALYZE CAMERA IMAGE
  // ============================================================

  async function captureAndAnalyze() {

    setLoading(true)
    setError(null)
    setResult(null)

    try {

      const res = await axios.post(
        `${API}/camera/capture`
      )

      setResult(res.data)

      if (
        res.data.captured_image_b64
      ) {

        setPreviewUrl(
          res.data.captured_image_b64
        )

      }

    } catch (err) {

      const d =
        err.response?.data?.error ||
        err.response?.data?.detail

      setError(
        typeof d === "object"
          ? JSON.stringify(d)
          : d ||
            "Capture failed."
      )

    } finally {

      setLoading(false)

    }
  }


  // ============================================================
  // DOWNLOAD PDF REPORT
  // ============================================================

  async function handleDownloadReport() {

    if (!result) return

    try {

      const res = await axios.post(
        `${API}/report/generate`,
        {
          result
        },
        {
          responseType: "blob"
        }
      )

      const url =
        window.URL.createObjectURL(
          new Blob([res.data])
        )

      const link =
        document.createElement("a")

      link.href = url

      link.setAttribute(
        "download",
        `microplastic_report_${Date.now()}.pdf`
      )

      document.body.appendChild(link)

      link.click()

      link.remove()

      window.URL.revokeObjectURL(url)

    } catch {

      alert(
        "PDF generation failed. Check the backend terminal for the error."
      )

    }
  }


  // ============================================================
  // PIE CHART DATA
  // ============================================================

  const pieData = result

    ? Object.entries(
        result.particle_counts?.by_class ||
        {}
      )
        .filter(
          ([_, value]) =>
            value > 0
        )
        .map(
          ([name, value]) => ({
            name,
            value
          })
        )

    : []


  // ============================================================
  // BAR CHART DATA
  // ============================================================

  const barData = result

    ? Object.entries(
        result.particle_counts?.by_class ||
        {}
      )
        .map(
          ([name, count]) => ({
            name,
            count
          })
        )

    : []

  const healthRiskByClass = {
    fiber: {
      label: "Fiber",
      concern: "Fibrous microplastics can irritate tissues and contribute to inflammatory responses. Their shape and small size can make them relevant to respiratory and digestive health.",
    },
    film: {
      label: "Film",
      concern: "Film-like microplastics can contribute to inflammation and oxidative stress, processes associated with damage to cells and tissues.",
    },
    fragment: {
      label: "Fragment",
      concern: "Fragment particles can irritate the digestive tract and contribute to inflammation and oxidative stress, affecting gastrointestinal health.",
    },
    pallet: {
      label: "Pellet",
      concern: "Pellet-like microplastics can contribute to inflammation and oxidative stress, which can affect cells and tissues in the body.",
    },
  }

  const detectedClasses = Object.entries(
    result?.particle_counts?.by_class || {}
  )
    .map(([type, count]) => ({
      type: type.toLowerCase(),
      count: Number(count) || 0,
    }))
    .filter(({ count }) => count > 0)
    .sort((a, b) => b.count - a.count)

  const healthSystemRows = Object.entries(result?.health_systems || {})
    .map(([name, values]) => ({
      name,
      score: Math.max(0, Math.min(100, Number(values?.score) || 0)),
      level: ["LOW", "MODERATE", "HIGH"].includes(values?.level)
        ? values.level
        : "LOW",
    }))
    .sort((a, b) => b.score - a.score)

  // ============================================================
  // RISK COLORS
  // ============================================================

  const RISK_COLOR = {

    LOW:
      "text-green-400 border-green-700 bg-green-950",

    MODERATE:
      "text-yellow-400 border-yellow-700 bg-yellow-950",

    HIGH:
      "text-red-400 border-red-700 bg-red-950"

  }


  // ============================================================
  // PAGE
  // ============================================================

  return (

    <div className="space-y-6">


      {/* ========================================================
          PAGE TITLE
      ======================================================== */}

      <div className="border-b border-gray-800 pb-4">

        <h2 className="text-base font-semibold text-gray-200">
          Sample Analysis
        </h2>

        <p className="text-xs text-gray-500 mt-1">

          Upload a microscope image or capture directly
          from a USB microscope.

          The system will run YOLO-based detection and
          produce a full analysis report.

        </p>

      </div>



      {/* ========================================================
          CAMERA SECTION
      ======================================================== */}

      <section
        className="border border-gray-800 rounded bg-gray-900"
      >

        <div
          className="px-4 py-3 border-b border-gray-800 flex items-center gap-2"
        >

          <span
            className="text-xs font-semibold text-gray-400 uppercase tracking-widest"
          >
            Live Camera Feed
          </span>


          {cameraOn && (

            <span
              className="flex items-center gap-1 text-xs text-green-400"
            >

              <span
                className="w-2 h-2 rounded-full bg-green-400 inline-block"
              />

              Active

            </span>

          )}

        </div>


        <div className="p-4 space-y-3">


          <div className="flex gap-2">

            <Btn
              onClick={startCamera}
              disabled={cameraOn}
            >
              Start Camera
            </Btn>


            <Btn
              onClick={stopCamera}
              disabled={!cameraOn}
              secondary
            >
              Stop Camera
            </Btn>


            <Btn
              onClick={captureAndAnalyze}
              disabled={
                !cameraOn ||
                loading
              }
            >

              {loading
                ? "Analyzing..."
                : "Capture and Analyze"}

            </Btn>

          </div>


          {cameraStatus && (

            <p className="text-xs text-gray-500">
              {cameraStatus}
            </p>

          )}


          {cameraOn ? (

            <img
              src={`${API}/camera/stream`}
              alt="Live camera feed"
              className="w-full max-h-72 object-contain border border-gray-700 rounded bg-black"
            />

          ) : (

            <div
              className="w-full h-44 border border-gray-800 rounded flex items-center justify-center text-gray-600 text-sm bg-gray-950"
            >

              Camera feed will appear here after starting.

            </div>

          )}

        </div>

      </section>



      {/* ========================================================
          DIVIDER
      ======================================================== */}

      <div
        className="flex items-center gap-3 text-xs text-gray-600"
      >

        <div className="flex-1 h-px bg-gray-800" />

        OR UPLOAD AN IMAGE FILE

        <div className="flex-1 h-px bg-gray-800" />

      </div>



      {/* ========================================================
          IMAGE UPLOAD
      ======================================================== */}

      <section

        className="border border-gray-700 border-dashed rounded bg-gray-900 p-8 text-center cursor-pointer hover:border-gray-500 transition-colors"

        onDragOver={e =>
          e.preventDefault()
        }

        onDrop={handleDrop}

        onClick={() =>
          fileInputRef.current.click()
        }

      >

        <input

          ref={fileInputRef}

          type="file"

          accept=".jpg,.jpeg,.png,.bmp"

          className="hidden"

          onChange={handleFileChange}

        />


        <p className="text-2xl mb-2">
          🔬
        </p>


        <p className="text-sm text-gray-300">

          Click to select a file
          or drag and drop

        </p>


        <p className="text-xs text-gray-600 mt-1">

          Accepted formats:
          JPG, PNG, BMP

        </p>

      </section>



      {/* ========================================================
          IMAGE PREVIEW
      ======================================================== */}

      {previewUrl && !cameraOn && (

        <div className="space-y-3">

          <img
            src={previewUrl}
            alt="Selected image"
            className="max-h-64 rounded border border-gray-700 object-contain"
          />


          <Btn
            onClick={handleAnalyze}
            disabled={loading}
          >

            {loading
              ? "Running detection..."
              : "Run Analysis"}

          </Btn>

        </div>

      )}



      {/* ========================================================
          ERROR
      ======================================================== */}

      {error && (

        <div
          className="border border-red-800 bg-red-950 rounded px-4 py-3 text-sm text-red-300"
        >

          Error: {error}

        </div>

      )}



      {/* ========================================================
          ANALYSIS RESULTS
      ======================================================== */}

      {result && (

        <div className="space-y-6">


          {/* ====================================================
              RESULTS HEADER
          ==================================================== */}

          <div
            className="border-b border-gray-800 pb-3 flex items-center justify-between"
          >

            <h2 className="text-base font-semibold text-gray-200">
              Analysis Results
            </h2>


            <button

              onClick={
                handleDownloadReport
              }

              className="text-xs border border-gray-600 text-gray-300 px-3 py-1.5 rounded hover:bg-gray-800 transition-colors"

            >

              Download PDF Report

            </button>

          </div>



          {/* ====================================================
              IMAGE QUALITY
          ==================================================== */}

          {result.quality && (

            <div
              className="text-xs border border-gray-700 rounded px-3 py-2 bg-gray-900 text-gray-400 flex gap-6"
            >

              <span>

                Image quality:{" "}

                <span
                  className={
                    result.quality.is_usable
                      ? "text-green-400"
                      : "text-yellow-400"
                  }
                >

                  {result.quality.is_usable
                    ? "Acceptable"
                    : "Low"}

                </span>

              </span>


              <span>
                Blur score:{" "}
                {result.quality.blur_score}
              </span>


              <span>
                Brightness:{" "}
                {result.quality.brightness}
              </span>

            </div>

          )}



          {/* ====================================================
              INPUT + YOLO OUTPUT
          ==================================================== */}

          <div
            className="grid grid-cols-1 md:grid-cols-2 gap-4"
          >


            <div
              className="border border-gray-800 rounded bg-gray-900 p-3"
            >

              <Label>
                Input Image
              </Label>

              <img
                src={previewUrl}
                alt="Input"
                className="w-full object-contain max-h-52 mt-2 rounded"
              />

            </div>


            <div
              className="border border-gray-800 rounded bg-gray-900 p-3"
            >

              <Label>
                YOLO Detection Output
              </Label>

              <img
                src={
                  result.detection
                    ?.annotated_image_b64
                }
                alt="Detection output"
                className="w-full object-contain max-h-52 mt-2 rounded"
              />

            </div>

          </div>



          {/* ====================================================
              DETECTION METRICS
          ==================================================== */}

          <div
            className="grid grid-cols-2 md:grid-cols-4 gap-3"
          >

            <MetricCard
              label="Particles Detected"
              value={
                result.detection
                  ?.total_count ?? 0
              }
              unit=""
            />


            <MetricCard
              label="Avg Confidence"
              value={(
                (
                  result.detection
                    ?.average_confidence ??
                  0
                ) * 100
              ).toFixed(1)}
              unit="%"
            />


            <MetricCard
              label="Concentration"
              value={
                result.concentration
                  ?.per_ml ?? 0
              }
              unit="particles/mL"
            />


            <MetricCard
              label="Avg Particle Size"
              value={
                result.size
                  ?.avg_length_um ?? 0
              }
              unit="um"
            />

          </div>



          {/* ====================================================
              CLASS DISTRIBUTION
          ==================================================== */}

          <div
            className="grid grid-cols-1 lg:grid-cols-2 gap-4"
          >


            {/* CLASS TABLE */}

            <section
              className="border border-gray-800 rounded bg-gray-900 p-4"
            >

              <Label>
                Class Distribution
              </Label>


              <table
                className="w-full mt-3 text-sm"
              >

                <thead>

                  <tr
                    className="text-xs text-gray-500 border-b border-gray-800"
                  >

                    <th
                      className="text-left pb-2 font-normal"
                    >
                      Class
                    </th>

                    <th
                      className="text-right pb-2 font-normal"
                    >
                      Count
                    </th>

                    <th
                      className="text-right pb-2 font-normal"
                    >
                      %
                    </th>

                    <th
                      className="text-right pb-2 font-normal"
                    >
                      conc./mL
                    </th>

                  </tr>

                </thead>


                <tbody>

                  {Object.entries(
                    result.particle_counts
                      ?.by_class || {}
                  ).map(
                    ([cls, count]) => (

                      <tr
                        key={cls}
                        className="border-b border-gray-900"
                      >

                        <td
                          className="py-2 flex items-center gap-2"
                        >

                          <span
                            className="w-2 h-2 rounded-sm inline-block"
                            style={{
                              backgroundColor:
                                CLASS_COLORS[
                                  cls
                                ] || "#888"
                            }}
                          />

                          <span
                            className="capitalize text-gray-300"
                          >
                            {cls}
                          </span>

                        </td>


                        <td
                          className="text-right text-gray-300"
                        >
                          {count}
                        </td>


                        <td
                          className="text-right text-gray-400"
                        >

                          {
                            result
                              .particle_counts
                              ?.percentages
                              ?.[cls] ?? 0
                          }%

                        </td>


                        <td
                          className="text-right text-gray-400"
                        >

                          {
                            result
                              .concentration
                              ?.by_class
                              ?.[cls] ?? 0
                          }

                        </td>

                      </tr>

                    )
                  )}

                </tbody>


                <tfoot>

                  <tr
                    className="text-xs text-gray-500"
                  >

                    <td
                      colSpan={4}
                      className="pt-3"
                    >

                      Dominant class:{" "}

                      <span
                        className="text-gray-300 capitalize"
                      >

                        {
                          result
                            .particle_counts
                            ?.dominant ||
                          "none"
                        }

                      </span>

                    </td>

                  </tr>

                </tfoot>

              </table>

            </section>



            {/* PIE CHART */}

            <section
              className="border border-gray-800 rounded bg-gray-900 p-4"
            >

              <Label>
                Class Distribution Chart
              </Label>


              <ResponsiveContainer
                width="100%"
                height={200}
              >

                <PieChart>

                  <Pie

                    data={pieData}

                    cx="50%"

                    cy="50%"

                    innerRadius={50}

                    outerRadius={80}

                    dataKey="value"

                    label={({
                      name,
                      percent
                    }) =>
                      `${name} ${(
                        percent * 100
                      ).toFixed(0)}%`
                    }

                    labelLine={false}

                  >

                    {pieData.map(
                      entry => (

                        <Cell
                          key={
                            entry.name
                          }
                          fill={
                            CLASS_COLORS[
                              entry.name
                            ] || "#888"
                          }
                        />

                      )
                    )}

                  </Pie>


                  <Tooltip
                    contentStyle={{
                      backgroundColor:
                        "#111827",
                      border:
                        "1px solid #374151",
                      fontSize: 12
                    }}
                  />

                </PieChart>

              </ResponsiveContainer>

            </section>

          </div>



          {/* ====================================================
              BAR CHART
          ==================================================== */}

          <section
            className="border border-gray-800 rounded bg-gray-900 p-4"
          >

            <Label>
              Particle Count by Class
            </Label>


            <ResponsiveContainer
              width="100%"
              height={200}
            >

              <BarChart
                data={barData}
                barSize={36}
                className="mt-3"
              >

                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#1f2937"
                />


                <XAxis
                  dataKey="name"
                  tick={{
                    fill: "#9ca3af",
                    fontSize: 11
                  }}
                />


                <YAxis
                  tick={{
                    fill: "#9ca3af",
                    fontSize: 11
                  }}
                  allowDecimals={false}
                />


                <Tooltip
                  contentStyle={{
                    backgroundColor:
                      "#111827",
                    border:
                      "1px solid #374151",
                    fontSize: 12
                  }}
                />


                <Bar
                  dataKey="count"
                  radius={[
                    2,
                    2,
                    0,
                    0
                  ]}
                >

                  {barData.map(
                    entry => (

                      <Cell
                        key={
                          entry.name
                        }
                        fill={
                          CLASS_COLORS[
                            entry.name
                          ] || "#888"
                        }
                      />

                    )
                  )}

                </Bar>

              </BarChart>

            </ResponsiveContainer>

          </section>



          {/* ====================================================
              PARTICLE SIZE + CONCENTRATION + EXPOSURE
          ==================================================== */}

          <div
            className="grid grid-cols-1 lg:grid-cols-3 gap-4"
          >


            {/* ==================================================
                PARTICLE SIZE
            ================================================== */}

            <section
              className="border border-gray-800 rounded-lg bg-gray-900 p-5"
            >

              <Label>
                Particle Size
              </Label>


              <div className="mt-4 space-y-3">

                <DataRow
                  label="Average"
                  value={`${result.size?.avg_length_um ?? 0} um`}
                  highlight
                />


                <DataRow
                  label="Min"
                  value={`${result.size?.min_length_um ?? 0} um`}
                />


                <DataRow
                  label="Max"
                  value={`${result.size?.max_length_um ?? 0} um`}
                />


                <DataRow
                  label="Avg area"
                  value={`${result.size?.avg_area_um2 ?? 0} um2`}
                />


                <DataRow
                  label="Calibration"
                  value={`${result.size?.um_per_pixel ?? 0.5} um/px`}
                />

              </div>


              <div
                className="mt-4 pt-3 border-t border-gray-800 text-xs text-gray-500 space-y-2"
              >

                <div
                  className="flex justify-between"
                >

                  <span>
                    Small (&lt;100 um)
                  </span>

                  <span className="text-gray-300">

                    {
                      result.size
                        ?.size_category_counts
                        ?.small ?? 0
                    }

                  </span>

                </div>


                <div
                  className="flex justify-between"
                >

                  <span>
                    Medium (100-500 um)
                  </span>

                  <span className="text-gray-300">

                    {
                      result.size
                        ?.size_category_counts
                        ?.medium ?? 0
                    }

                  </span>

                </div>


                <div
                  className="flex justify-between"
                >

                  <span>
                    Large (&gt;500 um)
                  </span>

                  <span className="text-gray-300">

                    {
                      result.size
                        ?.size_category_counts
                        ?.large ?? 0
                    }

                  </span>

                </div>

              </div>

            </section>



            {/* ==================================================
                CONCENTRATION
            ================================================== */}

            <section
              className="border border-gray-800 rounded-lg bg-gray-900 p-5"
            >

              <Label>
                Concentration
              </Label>


              <div className="mt-4 space-y-3">

                <DataRow
                  label="Detected particles"
                  value={
                    result.particle_counts
                      ?.total ??
                    result.detection
                      ?.total_count ??
                    0
                  }
                />


                <DataRow
                  label="Sample volume"
                  value={`${result.concentration?.sample_volume ?? 1} mL`}
                />


                <DataRow
                  label="Concentration"
                  value={`${result.concentration?.per_ml ?? 0} particles/mL`}
                  highlight
                />


                <DataRow
                  label="Level"
                  value={(
                    result.concentration
                      ?.level ||
                    "unknown"
                  ).toUpperCase()}
                  highlight
                />

              </div>


              <div
                className="mt-4 pt-3 border-t border-gray-800"
              >

                <p
                  className="text-xs text-gray-600 font-mono leading-relaxed"
                >

                  {
                    result.concentration
                      ?.formula ||
                    "Detected particles / sample volume"
                  }

                </p>

              </div>

            </section>



            {/* ==================================================
                EXPOSURE ESTIMATE
            ================================================== */}

            <section
              className="border border-gray-800 rounded-lg bg-gray-900 p-5"
            >

              <Label>
                Exposure Estimate
              </Label>


              <div className="mt-4 space-y-3">

                <DataRow
                  label="Water intake"
                  value={`${result.exposure?.daily_water_L ?? 0} L/day`}
                />


                <DataRow
                  label="Daily exposure"
                  value={`${Number(
                    result.exposure
                      ?.daily_particles ??
                    0
                  ).toLocaleString()} particles`}
                  highlight
                />


                <DataRow
                  label="Yearly exposure"
                  value={`${Number(
                    result.exposure
                      ?.yearly_particles ??
                    0
                  ).toLocaleString()} particles`}
                />

              </div>


              <div
                className="mt-4 pt-3 border-t border-gray-800"
              >

                <p
                  className="text-xs text-gray-600 leading-relaxed"
                >

                  Intake reference:
                  WHO recommended adult
                  daily water intake
                  (
                  {result.exposure?.daily_water_L ?? 0}
                  L/day).

                </p>

              </div>

            </section>

          </div>



          {/* ====================================================
              NEW:
              POTENTIAL HEALTH EFFECTS BY PARTICLE TYPE
          ==================================================== */}

          {detectedClasses.length > 0 && (
            <section className="relative overflow-hidden border border-cyan-900/70 rounded-xl bg-gradient-to-br from-gray-900 via-gray-900 to-cyan-950/40 p-5 shadow-lg shadow-black/20">
              <div className="mb-4">
                <Label>Potential Health Effects by Detected Particle</Label>
                <p className="mt-1 text-sm text-gray-400">
                  Health concerns for every particle type found in this sample
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {detectedClasses.map(({ type, count }, index) => {
                  const risk = healthRiskByClass[type]
                  if (!risk) return null

                  const isMostDetected = index === 0
                  const color = CLASS_COLORS[type] || "#888"

                  return (
                    <div
                      key={type}
                      className={`rounded-lg border p-4 ${isMostDetected ? "border-cyan-800 bg-gray-950/90 md:col-span-2" : "border-gray-800 bg-gray-950/60"}`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <div className="flex items-center gap-2">
                          <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: color }} />
                          <span className="text-sm font-semibold text-gray-100">{risk.label}</span>
                          {isMostDetected && (
                            <span className="rounded-full border border-cyan-900 bg-cyan-950/60 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-cyan-300">
                              Most detected
                            </span>
                          )}
                        </div>
                        <span className="text-xs text-gray-400">{count.toLocaleString()} detected</span>
                      </div>
                      <p className="mt-3 text-sm leading-relaxed text-gray-300">
                        {risk.concern}
                      </p>
                    </div>
                  )
                })}
              </div>
            </section>
          )}


          {/* HEALTH SYSTEM RELEVANCE */}
          <section className="overflow-hidden rounded-xl border border-gray-800 bg-gray-900 shadow-lg shadow-black/20">
            <div className="border-b border-gray-800 bg-gradient-to-r from-gray-900 to-cyan-950/30 px-5 py-4">
              <Label>Health Systems Associated with Exposure</Label>
              <p className="mt-1 text-sm text-gray-400">
                Primary health-system association: <span className="font-semibold text-cyan-300">
                  {healthSystemRows[0]?.score > 0
                    ? healthSystemRows[0].name
                    : "No detected particles"}
                </span>
              </p>
            </div>

            <div className="space-y-4 p-5">
              {healthSystemRows.length > 0 ? healthSystemRows.map((system, index) => {
                const fillColor = system.level === "HIGH"
                  ? "bg-rose-500"
                  : system.level === "MODERATE"
                    ? "bg-amber-400"
                    : "bg-emerald-400"

                const levelColor = system.level === "HIGH"
                  ? "text-rose-300"
                  : system.level === "MODERATE"
                    ? "text-amber-300"
                    : "text-emerald-300"

                return (
                  <div key={system.name} className="grid grid-cols-[minmax(0,1fr)_minmax(64px,1.3fr)_34px_66px] items-center gap-2 sm:grid-cols-[minmax(140px,1fr)_minmax(100px,2fr)_42px_84px] sm:gap-4">
                    <div className="flex min-w-0 items-center gap-2">
                      <span className="w-5 shrink-0 text-xs font-medium text-gray-600">{index + 1}.</span>
                      <span className="truncate text-sm font-medium text-gray-200">{system.name}</span>
                    </div>
                    <div
                      className="h-2.5 overflow-hidden rounded-full bg-gray-800 ring-1 ring-inset ring-gray-700/70"
                      role="progressbar"
                      aria-label={`${system.name} relevance`}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={system.score}
                    >
                      <div
                        className={`h-full rounded-full ${fillColor} transition-[width] duration-700 ease-out`}
                        style={{ width: `${system.score}%` }}
                      />
                    </div>
                    <span className="text-right text-sm font-semibold tabular-nums text-white">{system.score}</span>
                    <span className={`text-right text-[11px] font-bold tracking-wider ${levelColor}`}>{system.level}</span>
                  </div>
                )
              }) : (
                <p className="text-sm text-gray-500">Health-system scores are unavailable for this scan.</p>
              )}
            </div>
          </section>


          {/* ====================================================
              OVERALL RISK ASSESSMENT
          ==================================================== */}

          <section
            className={`border rounded p-5 ${
              RISK_COLOR[
                result.risk?.level
              ] ||
              "border-gray-700 bg-gray-900"
            }`}
          >

            <Label>
              Potential Health Risk Assessment
            </Label>


            <div
              className="mt-3 flex items-baseline gap-4"
            >

              <span
                className="text-3xl font-bold"
              >

                {
                  result.risk?.level ||
                  "UNKNOWN"
                }

              </span>


              <span
                className="text-sm text-gray-400"
              >

                Score:{" "}

                {
                  result.risk?.score ??
                  0
                }

                {" "}/ 3.0

              </span>

            </div>


            <p
              className="text-sm mt-2 text-gray-300"
            >

              {
                result.risk?.description ||
                "No risk assessment available."
              }

            </p>


            <div
              className="mt-3 text-xs text-gray-500 border-t border-gray-700 pt-3 leading-relaxed"
            >

              Reference: WHO (2022)
              Human Health Effects of Microplastics.

              <br />

              Marfella R, et al. (2024)
              "Microplastics and Nanoplastics
              in Atheromas and Cardiovascular Events"

            </div>

          </section>


        </div>

      )}

    </div>

  )
}



// ============================================================
// BUTTON COMPONENT
// ============================================================

function Btn({
  children,
  onClick,
  disabled,
  secondary
}) {

  return (

    <button

      onClick={onClick}

      disabled={disabled}

      className={`
        px-4
        py-2
        text-sm
        rounded
        border
        transition-colors

        disabled:opacity-40
        disabled:cursor-not-allowed

        ${
          secondary
            ? "border-gray-700 text-gray-400 hover:bg-gray-800"
            : "border-gray-600 text-gray-200 bg-gray-800 hover:bg-gray-700"
        }
      `}

    >

      {children}

    </button>

  )
}



// ============================================================
// LABEL COMPONENT
// ============================================================

function Label({
  children
}) {

  return (

    <p
      className="text-xs font-semibold text-gray-500 uppercase tracking-widest"
    >

      {children}

    </p>

  )
}



// ============================================================
// METRIC CARD
// ============================================================

function MetricCard({
  label,
  value,
  unit
}) {

  return (

    <div
      className="border border-gray-800 rounded bg-gray-900 p-4"
    >

      <p
        className="text-xs text-gray-500 uppercase tracking-wide"
      >

        {label}

      </p>


      <p
        className="text-2xl font-bold text-white mt-1"
      >

        {value}

      </p>


      {unit && (

        <p
          className="text-xs text-gray-600 mt-0.5"
        >

          {unit}

        </p>

      )}

    </div>

  )
}



// ============================================================
// DATA ROW
// ============================================================

function DataRow({
  label,
  value,
  highlight
}) {

  return (

    <div
      className="flex justify-between items-center gap-3 text-xs"
    >

      <span
        className="text-gray-500"
      >

        {label}

      </span>


      <span
        className={
          highlight
            ? "text-white font-semibold text-right"
            : "text-gray-300 text-right"
        }
      >

        {value}

      </span>

    </div>

  )
}



// ============================================================
// HEALTH EFFECT CARD
// ============================================================

function HealthEffectCard({
  type,
  count,
  effect
}) {

  const color =
    CLASS_COLORS[
      type.toLowerCase()
    ] || "#888"


  return (

    <div
      className="border border-gray-800 rounded-lg bg-gray-950 p-4"
    >

      {/* Header */}

      <div
        className="flex items-center justify-between mb-3"
      >

        <div
          className="flex items-center gap-2"
        >

          <span
            className="w-2.5 h-2.5 rounded-full"
            style={{
              backgroundColor: color
            }}
          />


          <span
            className="text-sm font-semibold text-gray-200"
          >

            {type}

          </span>

        </div>


        <span
          className="text-xs text-gray-500"
        >

          {count} detected

        </span>

      </div>


      {/* Effect */}

      <p
        className="text-xs text-gray-400 leading-relaxed"
      >

        {effect}

      </p>

    </div>

  )
}
