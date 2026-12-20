'use client';

import React, { useState } from 'react';
import { useApp } from '../../context/AppContext';
import { diagnoseCrop } from '../../lib/api';
import { CropDoctorDiagnosis } from '../../types';
import {
  Stethoscope,
  Camera,
  AlertTriangle,
  AlertCircle,
  ShieldCheck,
  RefreshCw,
  Sparkles,
  Volume2,
  X
} from 'lucide-react';

const CROPS = [
  { value: 'wheat', label: 'गेहूँ (Wheat)' },
  { value: 'mustard', label: 'सरसों (Mustard)' },
  { value: 'potato', label: 'आलू (Potato)' },
  { value: 'tomato', label: 'टमाटर (Tomato)' },
  { value: 'rice', label: 'धान (Rice)' },
  { value: 'cotton', label: 'कपास (Cotton)' },
  { value: 'maize', label: 'मक्का (Maize)' },
  { value: 'onion', label: 'प्याज (Onion)' },
  { value: 'chickpea', label: 'चना (Chickpea)' },
  { value: 'sugarcane', label: 'गन्ना (Sugarcane)' },
];

const SYMPTOM_CHIPS = [
  { hi: 'पीली धारियां / पाउडर', en: 'Yellow stripes / powder' },
  { hi: 'भूरे-काले धब्बे', en: 'Brown/black leaf spots' },
  { hi: 'पत्तियां मुड़ना', en: 'Leaf curling' },
  { hi: 'सफेद चूर्ण / फफूंद', en: 'White powdery patches' },
  { hi: 'माहू / सफेद मक्खी / इल्ली', en: 'Aphids / whitefly / worms' },
  { hi: 'पौधा मुरझाना / सूखना', en: 'Wilting / drying leaves' },
];

function compressImageToDataUrl(file: File, maxDim = 1024): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Could not read image file'));
    reader.onload = () => {
      const rawUrl = reader.result as string;
      const img = new Image();
      img.onload = () => {
        let { width, height } = img;
        if (width <= maxDim && height <= maxDim) {
          resolve(rawUrl);
          return;
        }
        const scale = maxDim / Math.max(width, height);
        width = Math.round(width * scale);
        height = Math.round(height * scale);
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(rawUrl);
          return;
        }
        ctx.drawImage(img, 0, 0, width, height);
        resolve(canvas.toDataURL('image/jpeg', 0.85));
      };
      img.onerror = () => resolve(rawUrl);
      img.src = rawUrl;
    };
    reader.readAsDataURL(file);
  });
}

export default function CropDoctorPage() {
  const { language } = useApp();
  const [selectedCrop, setSelectedCrop] = useState('wheat');
  const [symptomHint, setSymptomHint] = useState('');
  const [previewImage, setPreviewImage] = useState<string | null>(null);
  const [diagnosis, setDiagnosis] = useState<CropDoctorDiagnosis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const isHindi = language === 'hi';

  const handleImageChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg('');
    try {
      const compressed = await compressImageToDataUrl(file);
      setPreviewImage(compressed);
    } catch {
      setErrorMsg(
        isHindi
          ? 'फोटो पढ़ने में समस्या आई। कृपया दूसरी JPG/PNG फोटो चुनें।'
          : 'Could not read image file. Please select a valid JPG or PNG photo.'
      );
    }
  };

  const addSymptomChip = (text: string) => {
    setSymptomHint((prev) => {
      const current = prev.trim();
      if (!current) return text;
      if (current.toLowerCase().includes(text.toLowerCase())) return current;
      return `${current}, ${text}`;
    });
  };

  const speakReport = (res: CropDoctorDiagnosis) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const issue = isHindi ? res.detected_issue_hi : res.detected_issue_en;
    const steps = isHindi ? res.preventive_measures_hi : res.preventive_measures_en;
    const text = isHindi
      ? `${res.crop} की जांच रिपोर्ट। संभावित समस्या: ${issue}। उपचार: ${steps}`
      : `${res.crop} diagnosis report. Detected issue: ${issue}. Recommended steps: ${steps}`;
    const utterance = new SpeechSynthesisUtterance(text.replace(/[*#_~`]/g, ''));
    utterance.lang = isHindi ? 'hi-IN' : 'en-IN';
    utterance.rate = 0.95;
    window.speechSynthesis.speak(utterance);
  };

  const runDiagnosis = async () => {
    setErrorMsg('');
    try {
      setAnalyzing(true);
      const res = await diagnoseCrop(
        selectedCrop,
        symptomHint.trim() || undefined,
        previewImage || undefined
      );
      setDiagnosis(res);
    } catch (err: any) {
      setErrorMsg(
        err?.message ||
          (isHindi
            ? 'रोग निदान करने में समस्या आई। कृपया पुनः प्रयास करें।'
            : 'Error running crop diagnosis. Please try again.')
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const getSeverityBadgeStyle = (severity: CropDoctorDiagnosis['severity']) => {
    if (severity === 'Critical') return 'bg-red-100 text-red-800 border border-red-200';
    if (severity === 'High') return 'bg-orange-100 text-orange-800 border border-orange-200';
    if (severity === 'Moderate') return 'bg-amber-100 text-amber-800 border border-amber-200';
    return 'bg-emerald-100 text-emerald-800 border border-emerald-200';
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
          <Stethoscope className="w-6 h-6 text-forest" />
          <span>{isHindi ? 'एआई फसल डॉक्टर (AI Crop Doctor)' : 'AI Crop Doctor'}</span>
        </h1>
        <p className="text-slate-500 text-xs sm:text-sm mt-0.5">
          {isHindi
            ? 'फसल चुनें, लक्षण बताएं या पत्ती की तस्वीर अपलोड करें। एआई रोग व कीट की पहचान कर सुरक्षित उपचार सुझाएगा।'
            : 'Select your crop, describe symptoms, or upload a photo. AI identifies pathology and verified ICAR remedies.'}
        </p>
      </div>

      {errorMsg && (
        <div className="p-3.5 bg-red-50 border border-red-200 rounded-2xl flex items-start gap-2 text-red-700 text-xs">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Upload and Crop Selector Grid */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* Left: Input Card */}
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-xs space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">
              {isHindi ? '1. फसल चुनें (Select Crop)' : '1. Select Affected Crop'} *
            </label>
            <select
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              className="w-full text-xs p-3 rounded-xl border border-slate-300 focus:border-forest focus:outline-hidden capitalize font-semibold bg-white"
            >
              {CROPS.map((crop) => (
                <option key={crop.value} value={crop.value}>
                  {crop.label}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <label className="block text-xs font-bold text-slate-700">
              {isHindi ? '2. लक्षण विवरण (या नीचे से चुनें)' : '2. Describe Symptoms (or tap below)'}
            </label>
            <input
              type="text"
              placeholder={
                isHindi
                  ? 'उदा. पत्तियों पर पीली धारियां या भूरे धब्बे दिख रहे हैं...'
                  : 'e.g. Yellow stripes, brown spots, aphids, or leaf curling...'
              }
              value={symptomHint}
              onChange={(e) => setSymptomHint(e.target.value)}
              className="w-full text-xs p-3 rounded-xl border border-slate-300 focus:border-forest focus:outline-hidden"
            />
            <div className="flex flex-wrap gap-1.5">
              {SYMPTOM_CHIPS.map((chip, idx) => {
                const label = isHindi ? chip.hi : chip.en;
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => addSymptomChip(label)}
                    className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 hover:bg-emerald-50 text-slate-700 hover:text-forest border border-slate-200 hover:border-emerald-300 transition-colors cursor-pointer"
                  >
                    + {label}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Photo Upload Box */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-bold text-slate-700">
                {isHindi ? '3. पौधे या पत्ती की फोटो लें' : '3. Capture or Upload Crop Photo'}
              </label>
              {previewImage && (
                <button
                  type="button"
                  onClick={() => setPreviewImage(null)}
                  className="text-[11px] text-red-600 hover:underline flex items-center gap-0.5 cursor-pointer"
                >
                  <X className="w-3 h-3" />
                  <span>{isHindi ? 'फोटो हटाएं' : 'Remove'}</span>
                </button>
              )}
            </div>

            <label className="border-2 border-dashed border-slate-300 hover:border-forest rounded-2xl p-6 flex flex-col items-center justify-center cursor-pointer bg-slate-50 hover:bg-emerald-50/50 transition-all text-center">
              <input
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handleImageChange}
                className="hidden"
              />
              {previewImage ? (
                <div className="space-y-2">
                  <img
                    src={previewImage}
                    alt="Crop Preview"
                    className="max-h-40 rounded-xl mx-auto object-cover border border-slate-200"
                  />
                  <span className="text-[11px] text-forest font-semibold block">
                    {isHindi ? 'फोटो बदलें' : 'Change Photo'}
                  </span>
                </div>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-2xl bg-emerald-100 text-forest flex items-center justify-center mb-2">
                    <Camera className="w-6 h-6" />
                  </div>
                  <span className="text-xs font-bold text-slate-800 block">
                    {isHindi ? 'फोटो खींचें या गैलरी से चुनें' : 'Snap Photo or Upload File'}
                  </span>
                  <span className="text-[11px] text-slate-500 mt-0.5">
                    JPG, PNG (स्पष्ट पत्ता या फल की फोटो लें)
                  </span>
                </>
              )}
            </label>
          </div>

          <button
            type="button"
            onClick={runDiagnosis}
            disabled={analyzing}
            className="w-full py-3 rounded-xl bg-forest hover:bg-forest-800 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-md transition-all disabled:opacity-50 cursor-pointer"
          >
            {analyzing ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>{isHindi ? 'एआई विश्लेषण जारी है...' : 'AI Analyzing Symptoms...'}</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-golden" />
                <span>{isHindi ? 'रोग निदान शुरू करें' : 'Diagnose Plant Pathology'}</span>
              </>
            )}
          </button>
        </div>

        {/* Right: Diagnosis Result Card */}
        <div>
          {diagnosis ? (
            <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-md space-y-4 animate-in fade-in duration-300">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  {isHindi ? 'निदान रिपोर्ट' : 'Diagnosis Report'}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => speakReport(diagnosis)}
                    className="px-2.5 py-1 rounded-full bg-emerald-50 hover:bg-emerald-100 text-forest text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    <span>{isHindi ? 'सुनें' : 'Listen'}</span>
                  </button>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-bold ${getSeverityBadgeStyle(
                      diagnosis.severity
                    )}`}
                  >
                    {diagnosis.severity} {diagnosis.severity === 'Safe' ? 'Status' : 'Risk'}
                  </span>
                </div>
              </div>

              <div>
                <h3 className="text-xl font-bold text-slate-900">
                  {isHindi ? diagnosis.detected_issue_hi : diagnosis.detected_issue_en}
                </h3>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-xs text-forest font-semibold">
                    {isHindi ? 'सटीकता:' : 'Confidence:'} {diagnosis.confidence}
                  </span>
                  <span className="text-slate-300">|</span>
                  <span className="text-xs text-slate-500">{diagnosis.crop}</span>
                </div>
              </div>

              {/* Symptoms */}
              <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-100">
                <span className="text-xs font-bold text-slate-800 block mb-1">
                  {isHindi ? 'प्रमुख दृश्य लक्षण (Visual Symptoms):' : 'Key Visual Symptoms:'}
                </span>
                <p className="text-xs text-slate-600 leading-relaxed">
                  {isHindi ? diagnosis.symptoms_hi : diagnosis.symptoms_en}
                </p>
              </div>

              {/* Preventive Measures */}
              <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200">
                <span className="text-xs font-bold text-forest block mb-1.5 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-forest" />
                  <span>{isHindi ? 'अनुशंसित निवारक उपचार (ICAR Guidance):' : 'Recommended Management Measures:'}</span>
                </span>
                <div className="text-xs text-slate-800 whitespace-pre-line leading-relaxed">
                  {isHindi ? diagnosis.preventive_measures_hi : diagnosis.preventive_measures_en}
                </div>
              </div>

              {/* Expert Advice Badge */}
              {diagnosis.expert_advice_needed && (
                <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-2 text-xs text-amber-900">
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>
                    {isHindi
                      ? 'कृषि वैज्ञानिक सत्यापन आवश्यक: रासायनिक मात्रा हेतु नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।'
                      : 'Field verification recommended: Consult your nearest Krishi Vigyan Kendra (KVK) for certified pesticide application.'}
                  </span>
                </div>
              )}

              {/* Mandatory Disclaimer */}
              <p className="text-[11px] text-slate-400 italic pt-2 border-t border-slate-100">
                {isHindi ? diagnosis.disclaimer_hi : diagnosis.disclaimer_en}
              </p>
            </div>
          ) : (
            <div className="h-full min-h-[300px] rounded-3xl border-2 border-dashed border-slate-200 flex flex-col items-center justify-center p-8 text-center text-slate-400 bg-white">
              <Stethoscope className="w-12 h-12 stroke-[1.5] mb-2 text-slate-300" />
              <span className="text-xs font-bold text-slate-600">
                {isHindi ? 'कोई जांच रिपोर्ट नहीं है' : 'No Diagnosis Performed Yet'}
              </span>
              <span className="text-[11px] text-slate-400 mt-1 max-w-xs">
                {isHindi
                  ? 'बाईं ओर फसल चुनकर लक्षण लिखें या फोटो डालें और "रोग निदान शुरू करें" पर क्लिक करें।'
                  : 'Select your crop, add symptoms or a photo on the left, and click Diagnose to receive pathology analysis.'}
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
