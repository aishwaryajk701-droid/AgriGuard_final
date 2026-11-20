import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import CameraModal from './CameraModal';
import {
  Sprout,
  Camera,
  Upload,
  AlertTriangle,
  Cpu,
  Calendar,
  Sparkles,
  Eye,
  Trash2,
  Dna
} from 'lucide-react';

const CROP_NUTRITIONAL_DATA = {
  "Rice": {
    crop: "Paddy / Rice",
    headline: "Certified Genuine Rice Grain (Nutritional & Seed Profile)",
    proteins: "Oryzenin (Glutelin ~80%), Prolamins & Albumins (~7.5g - 8.5g per 100g)",
    carbohydrates: "Complex Amylose (18-24%) & Amylopectin (76-82%) starches (~78.2g per 100g)"
  },
  "Wheat": {
    crop: "Wheat",
    headline: "Certified Genuine Whole Grain Wheat (Food & Seed Grade)",
    proteins: "Gluten Complex (Gliadin, Glutenin) & Albumin (~12.8g - 14.2g per 100g)",
    carbohydrates: "Complex Starch polymers & Arabinoxylans (~71.2g per 100g)"
  },
  "Chickpea / Gram": {
    crop: "Chickpea / Gram",
    headline: "Certified Genuine Chickpea / Bengal Gram Profile",
    proteins: "Leghemoglobin & Storage Globulins (~19.0g - 22.0g per 100g)",
    carbohydrates: "Complex dietary fibers & slow-digestible starches (~60.0g per 100g)"
  },
  "Maize": {
    crop: "Maize / Corn",
    headline: "Certified Genuine Maize Kernel Profile",
    proteins: "Zein storage proteins (~8.5g - 9.5g per 100g)",
    carbohydrates: "Endosperm starch matrices (~74.0g per 100g)"
  },
  "Soybean": {
    crop: "Soybean",
    headline: "Certified Genuine High-Protein Oilseed Profile",
    proteins: "Glycinin and Beta-conglycinin (~36.0g - 40.0g per 100g)",
    carbohydrates: "Dietary oligosaccharides and complex fibers (~30.0g per 100g)"
  },
  "General Seed": {
    crop: "General Certified Seed",
    headline: "Certified Genuine Seed Standard",
    proteins: "Plant-specific storage globulins and albumins (~12.0% - 25.0%)",
    carbohydrates: "Endosperm complex starches (~50.0% - 70.0%)"
  }
};

const isSeedConforming = (seed) => {
  if (!seed) return false;
  const condition = String(seed.seed_condition || seed.condition || '').toUpperCase();
  return (
    seed.verdict === 'CONFORMING' ||
    seed.verdict === 'REAL' ||
    seed.is_genuine === true ||
    condition.includes('REAL') ||
    condition.includes('HIGH QUALITY') ||
    condition.includes('CONFORMING')
  );
};

const normalizeSeedAnalysis = (scan = {}) => {
  const detections = Array.isArray(scan.detections)
    ? scan.detections
    : Array.isArray(scan.individual_seeds)
      ? scan.individual_seeds
      : [];
  const detectedCount = scan.total_detected ?? scan.total_kernels ?? scan.total_seeds_count;
  const purity = scan.purity_percentage ?? scan.optical_conformity ?? scan.physical_purity_score;
  const conformingCount = scan.visually_conforming ?? scan.conforming_count ?? scan.real_seeds_count ??
    (detectedCount != null && purity != null ? Math.round(detectedCount * purity / 100) : undefined);
  const defectCount = scan.defect_flags ?? scan.defective_count ?? scan.fake_seeds_count ??
    (detectedCount != null && conformingCount != null ? detectedCount - conformingCount : undefined);

  return {
    ...scan,
    seed_crop_type: scan.seed_crop_type ?? scan.crop_type,
    total_detected: detectedCount ?? (detections.length || undefined),
    visually_conforming: conformingCount ?? (detections.length ? detections.filter(isSeedConforming).length : undefined),
    defect_flags: defectCount ?? (detections.length ? detections.filter((seed) => !isSeedConforming(seed)).length : undefined),
    purity_percentage: purity,
    image_url: scan.image_url,
    annotated_image_url: scan.annotated_image_url,
    individual_seeds: detections,
  };
};

export default function SeedAIView() {
  const [selectedCrop, setSelectedCrop] = useState('Rice');
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  const [referenceCropTab, setReferenceCropTab] = useState('Rice');

  const cropOptions = [
    { id: 'Rice', label: 'Paddy / Rice' },
    { id: 'Wheat', label: 'Wheat' },
    { id: 'Maize', label: 'Maize / Corn' },
    { id: 'Soybean', label: 'Soybean' },
    { id: 'Chickpea / Gram', label: 'Chickpea / Gram' },
    { id: 'Mustard', label: 'Mustard' },
    { id: 'General Seed', label: 'Other / General Seed' },
  ];

  useEffect(() => {
    loadSeedHistory();
  }, []);

  useEffect(() => {
    setReferenceCropTab(selectedCrop);
  }, [selectedCrop]);

  const [deletingId, setDeletingId] = useState(null);

  const loadSeedHistory = async () => {
    try {
      const response = await api.getSeedHistory();
      const pastScans = Array.isArray(response)
        ? response
        : Array.isArray(response?.history)
          ? response.history
          : [];
      const normalizedScans = pastScans.map(normalizeSeedAnalysis);
      setHistory(normalizedScans);
      return normalizedScans;
    } catch (err) {
      console.warn("Could not load seed history:", err);
      return [];
    }
  };

  const handleDeleteScan = async (e, scanId) => {
    e.stopPropagation();
    if (!window.confirm("Are you sure you want to delete this seed scan from history?")) {
      return;
    }
    setDeletingId(scanId);
    try {
      await api.deleteSeedScan(scanId);
      setHistory(prev => prev.filter(item => item.id !== scanId));
      if (analysisResult?.id === scanId) {
        setAnalysisResult(null);
      }
    } catch (err) {
      alert(err.message || "Failed to delete seed scan");
    } finally {
      setDeletingId(null);
    }
  };

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      setFile(selected);
      setPreviewUrl(URL.createObjectURL(selected));
      setError(null);
    }
  };

  const handleCameraCapture = (capturedFile) => {
    setFile(capturedFile);
    setPreviewUrl(URL.createObjectURL(capturedFile));
    setError(null);
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError("Please select or capture a seed image first");
      return;
    }
    await executeSeedAnalysis(file, selectedCrop);
  };

  const executeSeedAnalysis = async (fileToAnalyze, crop) => {
    setAnalyzing(true);
    setError(null);
    try {
      const startedAt = Date.now();
      const response = await api.uploadSeedAndAnalyze(crop, fileToAnalyze);
      const result = normalizeSeedAnalysis(response);
      setAnalysisResult(result);
      if (result.seed_crop_type) {
        setReferenceCropTab(result.seed_crop_type);
      }
      const pastScans = await loadSeedHistory();
      const savedScan = pastScans.find((scan) => (
        scan.seed_crop_type === crop &&
        scan.image_url &&
        Date.parse(scan.created_at) >= startedAt - 5000
      ));
      if (savedScan) {
        setAnalysisResult({
          ...result,
          id: savedScan.id,
          image_url: savedScan.image_url,
          annotated_image_url: savedScan.annotated_image_url,
          created_at: savedScan.created_at
        });
      }
    } catch (err) {
      setError(err.message || "Computer Vision analysis failed");
    } finally {
      setAnalyzing(false);
    }
  };

  const getScanVerdictCategory = (scan) => {
    if (!scan) return 'INCONCLUSIVE';
    const v = String(scan.verdict || scan.model_prediction || '').toUpperCase();
    if (v.includes('INVALID') || v.includes('FABRICATED') || v.includes('NON_SEED')) return 'INVALID';
    if (v.includes('AUTHENTICITY VERIFIED') || v === 'REAL' || v === 'GENUINE' || scan.is_genuine === true) return 'REAL';
    if (v.includes('REVIEW REQUIRED') || v === 'FAKE' || scan.is_genuine === false) return 'FAKE';
    return 'INCONCLUSIVE';
  };

  const individualSeeds = Array.isArray(analysisResult?.individual_seeds) ? analysisResult.individual_seeds : [];
  const totalSeeds = analysisResult?.total_detected ?? analysisResult?.total_kernels ?? analysisResult?.total_seeds_count ?? individualSeeds.length;
  const realSeeds = analysisResult?.visually_conforming ?? analysisResult?.conforming_count ?? analysisResult?.real_seeds_count ?? individualSeeds.filter(isSeedConforming).length;
  const fakeSeeds = analysisResult?.defect_flags ?? analysisResult?.defective_count ?? analysisResult?.fake_seeds_count ?? individualSeeds.filter((seed) => !isSeedConforming(seed)).length;
  const purityPercentage = analysisResult?.purity_percentage ?? analysisResult?.optical_conformity ?? analysisResult?.physical_purity_score;

  const verdictText = String(analysisResult?.verdict || '').toUpperCase();
  const isInvalidVerdict = verdictText.includes('INVALID') || verdictText.includes('FABRICATED');
  const isVerifiedVerdict = verdictText.includes('AUTHENTICITY VERIFIED');

  const activeNutrProfile = CROP_NUTRITIONAL_DATA[analysisResult?.seed_crop_type] || CROP_NUTRITIONAL_DATA[referenceCropTab] || CROP_NUTRITIONAL_DATA["General Seed"];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Module Title Banner */}
      <div className="bg-gradient-to-r from-emerald-950/70 via-slate-900 to-teal-950/70 border border-emerald-500/30 rounded-3xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <div className="flex items-center space-x-2 text-emerald-400 font-bold text-xs uppercase tracking-wider mb-2">
              <Cpu className="w-4 h-4" />
              <span>Computer Vision Morphological Scanner</span>
            </div>
            <h1 className="text-3xl font-black text-white tracking-tight">
              Seed AI: Multi-Crop Variety Inspection & Quality Screening
            </h1>
            <p className="text-sm text-slate-300 mt-2">
              Select your crop variety, capture or upload seed samples, and click analyze to measure visible conformity and defect indicators.
            </p>
          </div>

          <div className="bg-slate-950/80 border border-slate-800 p-4 rounded-2xl text-center min-w-[170px]">
            <span className="text-xs text-slate-400 font-semibold block uppercase">Total Scans Recorded</span>
            <span className="text-3xl font-extrabold text-emerald-400 font-mono mt-1 block">
              {history.length}
            </span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Variety Selector & Upload */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-5">
            <h3 className="text-base font-bold text-white flex items-center space-x-2">
              <Sprout className="w-5 h-5 text-emerald-400" />
              <span>1. Select Variety & Capture Sample</span>
            </h3>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                Seed Crop Variety Baseline
              </label>
              <select
                value={selectedCrop}
                onChange={(e) => setSelectedCrop(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500"
              >
                {cropOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-2">
                Seed Photo Sample
              </label>

              {previewUrl ? (
                <div className="relative aspect-video w-full rounded-xl overflow-hidden border border-slate-700 bg-black group">
                  <img src={previewUrl} alt="Seed preview" className="w-full h-full object-contain" />
                  <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center space-x-3">
                    <button
                      type="button"
                      onClick={() => setIsCameraOpen(true)}
                      className="px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-semibold hover:bg-slate-700 flex items-center space-x-1"
                    >
                      <Camera className="w-3.5 h-3.5" />
                      <span>Retake with Camera</span>
                    </button>
                    <label className="px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-semibold hover:bg-slate-700 flex items-center space-x-1 cursor-pointer">
                      <Upload className="w-3.5 h-3.5" />
                      <span>Change File</span>
                      <input type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
                    </label>
                  </div>
                </div>
              ) : (
                <div className="border-2 border-dashed border-slate-800 hover:border-emerald-500/50 rounded-2xl p-6 text-center transition-colors bg-slate-950/40">
                  <Sprout className="w-10 h-10 text-emerald-500/50 mx-auto mb-3" />
                  <p className="text-xs text-slate-300 mb-1 font-semibold">
                    Upload seed photo or capture live
                  </p>
                  <p className="text-[11px] text-slate-500 mb-4">
                    Place seeds separated on a clean background for reliable visual screening
                  </p>

                  <div className="flex flex-col sm:flex-row items-center justify-center gap-2">
                    <button
                      type="button"
                      onClick={() => setIsCameraOpen(true)}
                      className="w-full sm:w-auto px-4 py-2 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 text-xs font-bold flex items-center justify-center space-x-2 transition-all"
                    >
                      <Camera className="w-4 h-4" />
                      <span>Open Camera</span>
                    </button>

                    <label className="w-full sm:w-auto px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-bold flex items-center justify-center space-x-2 cursor-pointer transition-all">
                      <Upload className="w-4 h-4" />
                      <span>Choose File</span>
                      <input type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
                    </label>
                  </div>
                </div>
              )}
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="button"
              onClick={handleAnalyze}
              disabled={!file || analyzing}
              className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-bold text-sm shadow-lg shadow-emerald-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2 cursor-pointer"
            >
              {analyzing ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  <span>Analyzing Seed Quality...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Run Seed AI Screening</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right Column: Results & History */}
        <div className="lg:col-span-7 space-y-6">
          {analysisResult ? (
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-6">
              {/* Dynamic Verdict Banner */}
              <div className={`p-6 rounded-2xl border-2 shadow-xl ${
                isInvalidVerdict
                  ? 'bg-rose-950/40 border-rose-500/60 text-rose-200'
                  : isVerifiedVerdict
                    ? 'bg-emerald-950/40 border-emerald-500/60 text-emerald-200'
                    : 'bg-amber-950/40 border-amber-500/60 text-amber-200'
              }`}>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div>
                    <span className="text-[11px] font-bold uppercase tracking-widest text-slate-400">
                      {analysisResult.seed_crop_type || selectedCrop} Inspection Result
                    </span>
                    <div className="mt-1.5">
                      <span className={`inline-flex items-center px-4 py-1.5 rounded-xl text-base font-black tracking-wide border shadow-lg ${
                        isInvalidVerdict
                          ? 'bg-rose-500/20 text-rose-200 border-rose-400/60'
                          : isVerifiedVerdict
                            ? 'bg-emerald-500/20 text-emerald-200 border-emerald-400/60'
                            : 'bg-amber-500/20 text-amber-200 border-amber-400/60'
                      }`}>
                        {analysisResult.verdict || 'SCREENING VERDICT UNAVAILABLE'}
                      </span>
                    </div>
                  </div>
                  <div className={`px-5 py-3 rounded-2xl text-center border shrink-0 ${
                    isInvalidVerdict
                      ? 'bg-rose-900/30 border-rose-500/40 text-rose-200'
                      : 'bg-emerald-900/30 border-emerald-500/40 text-emerald-200'
                  }`}>
                    <span className="text-[10px] uppercase font-bold tracking-wider block">Optical Conformity</span>
                    <span className="text-3xl font-black font-mono block">{purityPercentage ?? '—'}{purityPercentage != null ? '%' : ''}</span>
                    <span className="text-[9px] block mt-1">Not laboratory-measured purity</span>
                  </div>
                </div>
              </div>

              {/* Visual Image Inspector with Annotated Boxes */}
              <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-5 space-y-4">
                <h4 className="text-xs font-bold text-white uppercase tracking-wider flex items-center space-x-2">
                  <Eye className="w-4 h-4 text-emerald-400" />
                  <span>Visual Inspection & Segmented Kernels</span>
                </h4>
                <div className="relative aspect-video w-full rounded-xl overflow-hidden border border-slate-800 bg-black flex items-center justify-center">
                  <img
                    src={analysisResult.annotated_image_url || analysisResult.image_url || previewUrl}
                    alt="Seed analysis detection view"
                    className="w-full h-full object-contain"
                  />
                </div>
                <div className="grid grid-cols-3 gap-2.5 pt-1">
                  <div className="bg-slate-900/80 border border-slate-800 p-3 rounded-xl text-center">
                    <span className="text-[10px] text-slate-400 font-semibold uppercase block">Total Kernels</span>
                    <span className="text-xl font-black text-white font-mono mt-0.5 block">{totalSeeds}</span>
                  </div>
                  <div className="bg-emerald-950/40 border border-emerald-500/40 p-3 rounded-xl text-center">
                    <span className="text-[10px] text-emerald-400 font-bold uppercase block">Visually Conforming</span>
                    <span className="text-xl font-black text-emerald-400 font-mono mt-0.5 block">{realSeeds}</span>
                  </div>
                  <div className="bg-amber-950/30 border border-amber-500/40 p-3 rounded-xl text-center">
                    <span className="text-[10px] text-amber-300 font-bold uppercase block">Defect Flags</span>
                    <span className="text-xl font-black text-amber-300 font-mono mt-0.5 block">{fakeSeeds}</span>
                  </div>
                </div>

                {individualSeeds.length > 0 ? (
                  <div className="space-y-2 pt-2">
                    <h5 className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Detection Details</h5>
                    {individualSeeds.map((seed, index) => (
                      <div key={`${seed.class || 'seed'}-${index}`} className="flex items-center justify-between gap-3 bg-slate-900/80 border border-slate-800 rounded-lg px-3 py-2 text-xs">
                        <span className="text-slate-200">
                          {seed.class || seed.crop_type || `Detection ${index + 1}`}
                        </span>
                        <span className={isSeedConforming(seed) ? 'text-emerald-400' : 'text-amber-300'}>
                          {seed.seed_condition || seed.verdict || seed.condition || 'Condition unavailable'}
                        </span>
                        {seed.confidence != null && (
                          <span className="text-slate-400 font-mono">
                            {`${Math.round(Number(seed.confidence) * (Number(seed.confidence) <= 1 ? 100 : 1))}%`}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-center text-xs text-slate-400 mt-2">
                    ⚠️ No individual seeds or valid kernels detected. Image marked as <span className="text-rose-400 font-bold">{analysisResult.verdict}</span>.
                  </div>
                )}
              </div>

              {/* Nutritional Profile */}
              {activeNutrProfile && (
                <div className="bg-gradient-to-b from-emerald-950/50 to-slate-950/90 border-2 border-emerald-500/60 rounded-2xl p-6 space-y-4 shadow-xl">
                  <div className="flex items-center space-x-3 border-b border-emerald-500/20 pb-3">
                    <div className="p-2.5 rounded-xl bg-emerald-500/20 text-emerald-400 border border-emerald-500/40">
                      <Dna className="w-6 h-6" />
                    </div>
                    <div>
                      <span className="text-[10px] font-black uppercase tracking-widest text-emerald-400 block">Nutritional & Health Profile</span>
                      <h3 className="text-base font-black text-white">{activeNutrProfile.headline}</h3>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div className="bg-slate-900/90 border border-emerald-500/30 p-3.5 rounded-xl">
                      <span className="font-bold text-emerald-400 block mb-1">Proteins:</span>
                      <p className="text-slate-200">{activeNutrProfile.proteins}</p>
                    </div>
                    <div className="bg-slate-900/90 border border-emerald-500/30 p-3.5 rounded-xl">
                      <span className="font-bold text-teal-400 block mb-1">Carbohydrates:</span>
                      <p className="text-slate-200">{activeNutrProfile.carbohydrates}</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-6">
              <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-12 text-center flex flex-col items-center justify-center min-h-[300px]">
                <div className="w-16 h-16 rounded-2xl bg-slate-800/80 flex items-center justify-center text-slate-500 mb-4">
                  <Cpu className="w-8 h-8" />
                </div>
                <h3 className="text-lg font-bold text-white mb-2">No Seed Scan Selected</h3>
                <p className="text-xs text-slate-400 max-w-sm">
                  Select your crop variety, upload or capture your seed sample, and click "Run Seed AI Screening" to view full detection results.
                </p>
              </div>
            </div>
          )}

          {/* Past Seed Scans History List */}
          {history.length > 0 && (
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-4">
              <h4 className="text-sm font-bold text-white flex items-center space-x-2">
                <Calendar className="w-4 h-4 text-emerald-400" />
                <span>Your Previous Seed Scans ({history.length})</span>
              </h4>

              <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                {history.map((scan) => {
                  const scanCategory = getScanVerdictCategory(scan);
                  const isScanReal = scanCategory === 'REAL';
                  const isScanInvalid = scanCategory === 'INVALID';

                  return (
                    <div
                      key={scan.id}
                      onClick={() => {
                        setAnalysisResult(scan);
                        if (scan.seed_crop_type) {
                          setSelectedCrop(scan.seed_crop_type);
                        }
                      }}
                      className="flex items-center justify-between p-3 rounded-xl bg-slate-950/70 border border-slate-800 hover:border-emerald-500/40 cursor-pointer transition-colors"
                    >
                      <div className="flex items-center space-x-3">
                        {scan.annotated_image_url || scan.image_url ? (
                          <img src={scan.annotated_image_url || scan.image_url} alt="Seed" className="w-10 h-10 rounded-lg object-cover border border-slate-800" />
                        ) : (
                          <div className="w-10 h-10 rounded-lg bg-slate-800 flex items-center justify-center">
                            <Sprout className="w-5 h-5 text-emerald-400" />
                          </div>
                        )}
                        <div>
                          <span className="text-xs font-bold text-white block">
                            {scan.seed_crop_type || 'Seed Scan'}
                          </span>
                          <span className="text-[11px] text-slate-400">
                            {scan.created_at ? new Date(scan.created_at).toLocaleDateString() : 'Recent'} • {scan.visually_conforming ?? '—'} conforming / {scan.defect_flags ?? '—'} flagged
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center space-x-2">
                        <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${
                          isScanReal 
                            ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' 
                            : isScanInvalid
                              ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                              : 'bg-amber-500/20 text-amber-200 border-amber-500/30'
                        }`}>
                          {scanCategory === 'REAL' ? 'VERIFIED' : scanCategory === 'INVALID' ? 'INVALID' : 'REVIEW'}
                        </span>

                        <button
                          type="button"
                          title="Delete scan"
                          onClick={(e) => handleDeleteScan(e, scan.id)}
                          disabled={deletingId === scan.id}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 border border-transparent hover:border-rose-500/20 transition-all cursor-pointer"
                        >
                          {deletingId === scan.id ? (
                            <div className="w-3.5 h-3.5 border-2 border-rose-400 border-t-transparent rounded-full animate-spin" />
                          ) : (
                            <Trash2 className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Live Camera Modal */}
      {isCameraOpen && (
        <CameraModal
          title={`Capture ${selectedCrop} Seed Sample`}
          onClose={() => setIsCameraOpen(false)}
          onCapture={handleCameraCapture}
        />
      )}
    </div>
  );
}