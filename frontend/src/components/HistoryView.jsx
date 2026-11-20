import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import AnalysisReportView from './AnalysisReportView';
import {
  History,
  Satellite,
  Droplets,
  Sprout,
  MapPin,
  Calendar,
  Search,
  Filter,
  ArrowRight,
  ShieldCheck,
  Eye,
  AlertTriangle
} from 'lucide-react';

export default function HistoryView() {
  const [historyItems, setHistoryItems] = useState([]);
  const [category, setCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedAnalysis, setSelectedAnalysis] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getUnifiedHistory();
      const savedHistory = Array.isArray(data?.history) ? data.history : [];
      let fieldList = [];
      const warnings = [];
      try {
        const fields = await api.getFields();
        fieldList = Array.isArray(fields) ? fields : [];
      } catch (fieldsError) {
        console.warn("Could not load fields for saved disaster timelines:", fieldsError);
        warnings.push("Field disaster timelines could not be retrieved.");
      }

      let failedTimelines = 0;
      const fieldTimelines = await Promise.all(fieldList.map(async (field) => {
        try {
          const response = await api.getFieldTimeline(field.id);
          const timeline = Array.isArray(response?.timeline) ? response.timeline : [];
          return timeline
            .filter((record) => String(record.id || '').startsWith('assess_') || String(record.id || '').startsWith('report_'))
            .map((record) => ({
              id: `${field.id}:${record.id}`,
              record_type: String(record.id).startsWith('assess_') ? 'disaster_assessment' : 'farmer_damage_report',
              title: record.event_title,
              description: record.description,
              field_id: field.id,
              field_name: field.name,
              location_name: field.location_name,
              status_badge: record.badge,
              created_at: record.timestamp,
              status_color: record.status_color
            }));
        } catch (timelineError) {
          failedTimelines += 1;
          console.warn(`Could not load saved timeline for field ${field.id}:`, timelineError);
          return [];
        }
      }));

      const combinedHistory = [...savedHistory, ...fieldTimelines.flat()]
        .sort((left, right) => new Date(right.created_at).getTime() - new Date(left.created_at).getTime());
      setHistoryItems(combinedHistory);
      if (failedTimelines > 0) {
        warnings.push(`Saved disaster timelines could not be retrieved for ${failedTimelines} field${failedTimelines === 1 ? '' : 's'}.`);
      }
      if (warnings.length > 0) setError(`${warnings.join(' ')} Other history records are shown.`);
    } catch (err) {
      setError(err.message || "Could not retrieve activity timeline");
    } finally {
      setLoading(false);
    }
  };

  const handleOpenRecord = async (item) => {
    if (item.record_type === 'satellite_analysis' || item.record_type === 'soil_analysis') {
      try {
        const fullAnalysis = await api.getAnalysisDetails(item.id);
        setSelectedAnalysis(fullAnalysis);
      } catch (err) {
        alert("Failed to load full analysis details: " + err.message);
      }
    }
  };

  const filteredItems = historyItems.filter((item) => {
    if (category !== 'all') {
      const searchableText = [
        item.record_type,
        item.title,
        item.description,
        item.status_badge
      ].filter(Boolean).join(' ').toLowerCase();
      const categoryMatches = {
        seed: item.record_type === 'seed_analysis',
        soil: item.record_type === 'soil_analysis',
        crop: searchableText.includes('crop') || searchableText.includes('recommendation'),
        field: item.record_type === 'field_created',
        recovery: searchableText.includes('recovery'),
        gov_report: searchableText.includes('government'),
        flood: searchableText.includes('flood'),
        earthquake: searchableText.includes('earthquake')
      };
      if (category === 'volcano' && !searchableText.includes('volcano')) return false;
      if (category === 'landslide' && !searchableText.includes('landslide')) return false;
      if (!(categoryMatches[category] ?? searchableText.includes(category))) return false;
    }
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      item.title?.toLowerCase().includes(q) ||
      item.field_name?.toLowerCase().includes(q) ||
      item.status_badge?.toLowerCase().includes(q) ||
      item.location_name?.toLowerCase().includes(q) ||
      item.description?.toLowerCase().includes(q)
    );
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-2">
            <History className="w-8 h-8 text-emerald-400" />
            <span>Activity & Analysis History</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Complete persistent audit log of your fields, satellite passes, flood condition reports, and seed scans.
          </p>
        </div>
      </div>

      {/* If an old analysis is opened, display complete report */}
      {selectedAnalysis ? (
        <div className="space-y-4">
          <button
            onClick={() => setSelectedAnalysis(null)}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold transition-colors flex items-center space-x-2"
          >
            <span>← Back to Timeline</span>
          </button>
          <AnalysisReportView
            analysis={selectedAnalysis}
            onClose={() => setSelectedAnalysis(null)}
          />
        </div>
      ) : (
        <div className="space-y-6">
          {/* Filter & Search Bar */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex flex-col md:flex-row items-center justify-between gap-4">
            {/* Filter buttons */}
            <div className="flex flex-wrap gap-1.5 w-full md:w-auto">
              {[
                { id: 'all', label: 'All Activities' },
                { id: 'flood', label: '🌊 Flood' },
                { id: 'earthquake', label: '🌎 Earthquake' },
                { id: 'volcano', label: '🌋 Volcano' },
                { id: 'soil', label: '🌱 Soil Health' },
                { id: 'crop', label: '🌾 Crop' },
                { id: 'recovery', label: '🔄 Recovery' },
                { id: 'gov_report', label: '📄 Gov Report' },
                { id: 'seed', label: '🔬 Seed AI' },
                { id: 'field', label: '📍 Fields' },
              ].map((cat) => (
                <button
                  key={cat.id}
                  onClick={() => setCategory(cat.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    category === cat.id
                      ? 'bg-emerald-500 text-white shadow-sm'
                      : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>

            {/* Search Input */}
            <div className="relative w-full md:w-72">
              <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search history records..."
                className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
              />
            </div>
          </div>

          {error && (
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
              {error}
            </div>
          )}

          {/* Timeline List */}
          {loading ? (
            <div className="p-12 text-center text-slate-500 text-xs">
              <div className="w-6 h-6 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
              <span>Loading persistent history...</span>
            </div>
          ) : filteredItems.length > 0 ? (
            <div className="space-y-3">
              {filteredItems.map((item, idx) => {
                const isClickable = ['satellite_analysis', 'soil_analysis'].includes(item.record_type);
                return (
                  <div
                    key={idx}
                    onClick={() => isClickable && handleOpenRecord(item)}
                    className={`bg-slate-900/80 border border-slate-800 rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 transition-all ${
                      isClickable
                        ? 'hover:border-emerald-500/40 hover:bg-slate-900 cursor-pointer group'
                        : ''
                    }`}
                  >
                    <div className="flex items-start space-x-4">
                      {/* Icon based on record type */}
                      <div className={`p-3 rounded-xl shrink-0 mt-0.5 ${
                        item.record_type === 'satellite_analysis'
                          ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                          : item.record_type === 'soil_analysis'
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                          : item.record_type === 'seed_analysis'
                          ? 'bg-teal-500/10 text-teal-400 border border-teal-500/20'
                          : 'bg-slate-800 text-slate-300 border border-slate-700'
                      }`}>
                        {item.record_type === 'satellite_analysis' ? (
                          <Satellite className="w-5 h-5" />
                        ) : item.record_type === 'soil_analysis' ? (
                          <Droplets className="w-5 h-5" />
                        ) : item.record_type === 'seed_analysis' ? (
                          <Sprout className="w-5 h-5" />
                        ) : (
                          <MapPin className="w-5 h-5" />
                        )}
                      </div>

                      <div>
                        <div className="flex items-center space-x-2">
                          <h4 className="text-sm font-bold text-white group-hover:text-emerald-400 transition-colors">
                            {item.title}
                          </h4>
                          <span className="text-[10px] text-slate-500 font-mono">
                            #{item.id}
                          </span>
                        </div>
                        <p className="text-xs text-slate-400 mt-0.5">
                          {item.location_name} {item.field_name && `• Field: ${item.field_name}`}
                        </p>
                        <div className="flex items-center space-x-2 text-[11px] text-slate-500 mt-2">
                          <Calendar className="w-3.5 h-3.5" />
                          <span>
                            {new Date(item.created_at).toLocaleDateString()} at {new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Status & Action */}
                    <div className="flex items-center space-x-3 self-end sm:self-center">
                      {item.image_url && (
                        <img
                          src={item.image_url}
                          alt="Thumbnail"
                          className="w-10 h-10 rounded-lg object-cover border border-slate-800"
                        />
                      )}
                      <span className={`text-xs font-bold px-3 py-1 rounded-full border ${
                        item.status_badge?.includes('Healthy') || item.status_badge?.includes('Authentic')
                          ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                          : item.status_badge?.includes('Severely') || item.status_badge?.includes('Unsuitable')
                          ? 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                          : 'bg-slate-800 text-slate-300 border-slate-700'
                      }`}>
                        {item.status_badge}
                      </span>
                      {isClickable && (
                        <span className="text-xs text-slate-500 group-hover:text-emerald-400 flex items-center space-x-1 font-semibold pl-2">
                          <span>Inspect Report</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="bg-slate-900/40 border border-slate-800 rounded-2xl p-12 text-center text-slate-400 text-xs">
              No activity matching filter criteria.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
