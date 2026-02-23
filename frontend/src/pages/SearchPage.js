import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Search, FileText, MapPin, Briefcase, Star, Loader2, Filter } from 'lucide-react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://127.0.0.1:8000/api';

function SearchPage() {
  const [jobDescription, setJobDescription] = useState('');
  const [topK, setTopK] = useState(3);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    skills: '',
    minYearsExperience: '',
    location: ''
  });
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false);

  const handleSearch = async () => {
    if (!jobDescription.trim()) {
      alert('Please enter a job description');
      return;
    }

    setLoading(true);
    try {
      const requestData = {
        job_description: jobDescription,
        top_k: topK,
      };

      // Add filters if they have values
      const hasFilters = filters.skills || filters.minYearsExperience || filters.location;
      if (hasFilters) {
        requestData.filters = {
          ...(filters.skills && { skills: filters.skills.split(',').map(s => s.trim()) }),
          ...(filters.minYearsExperience && { min_years_experience: parseInt(filters.minYearsExperience) }),
          ...(filters.location && { location: filters.location }),
        };
      }

      const response = await axios.post(`${API_BASE}/search/semantic`, requestData);
      setResults(response.data.results);
    } catch (error) {
      console.error('Search failed:', error);
      alert('Search failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (score) => {
    if (score >= 0.8) return 'text-green-400';
    if (score >= 0.6) return 'text-yellow-400';
    if (score >= 0.4) return 'text-orange-400';
    return 'text-red-400';
  };

  const getScoreLabel = (score) => {
    if (score >= 0.8) return 'Excellent Match';
    if (score >= 0.6) return 'Good Match';
    if (score >= 0.4) return 'Fair Match';
    return 'Poor Match';
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  const clearResults = () => {
    setResults([]);
    setJobDescription('');
    setFilters({ skills: '', minYearsExperience: '', location: '' });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-8"
    >
      {/* Header */}
      <div className="text-center">
        <h1 className="text-4xl font-bold mb-4 gradient-text">Semantic Search</h1>
        <p className="text-gray-400 text-lg">
          Find the best matching resumes using AI-powered semantic search
        </p>
      </div>

      {/* Search Form */}
      <div className="glass rounded-2xl p-8">
        <div className="space-y-6">
          {/* Job Description */}
          <div>
            <label className="block text-lg font-medium mb-3">Job Description</label>
            <textarea
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Enter the job description, requirements, and desired skills..."
              rows={6}
              className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors resize-none"
            />
          </div>

          {/* Search Options */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium mb-2">Top Results</label>
              <select
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value))}
                className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
              >
                {[1, 2, 3, 4, 5].map(num => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
            </div>

            <div className="flex items-end">
              <button
                onClick={() => setShowAdvancedFilters(!showAdvancedFilters)}
                className="btn-secondary flex items-center space-x-2"
              >
                <Filter className="w-4 h-4" />
                <span>Advanced Filters</span>
              </button>
            </div>
          </div>

          {/* Advanced Filters */}
          {showAdvancedFilters && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              className="space-y-4 pt-4 border-t border-gray-700"
            >
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Skills (comma-separated)</label>
                  <input
                    type="text"
                    value={filters.skills}
                    onChange={(e) => setFilters(prev => ({ ...prev, skills: e.target.value }))}
                    placeholder="e.g., Python, React, AWS"
                    className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Min Years Experience</label>
                  <input
                    type="number"
                    value={filters.minYearsExperience}
                    onChange={(e) => setFilters(prev => ({ ...prev, minYearsExperience: e.target.value }))}
                    placeholder="e.g., 2"
                    min="0"
                    max="50"
                    className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Location</label>
                  <input
                    type="text"
                    value={filters.location}
                    onChange={(e) => setFilters(prev => ({ ...prev, location: e.target.value }))}
                    placeholder="e.g., Bengaluru, Remote"
                    className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
                  />
                </div>
              </div>
            </motion.div>
          )}

          {/* Search Button */}
          <div className="flex space-x-4">
            <button
              onClick={handleSearch}
              disabled={loading || !jobDescription.trim()}
              className="flex-1 btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (
                <div className="flex items-center justify-center space-x-2">
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span>Searching...</span>
                </div>
              ) : (
                <div className="flex items-center justify-center space-x-2">
                  <Search className="w-5 h-5" />
                  <span>Find Matches</span>
                </div>
              )}
            </button>
            
            {results.length > 0 && (
              <button
                onClick={clearResults}
                className="btn-secondary"
              >
                Clear
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Results */}
      {results.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          <div className="flex justify-between items-center">
            <h2 className="text-2xl font-bold">Search Results</h2>
            <p className="text-gray-400">
              Found {results.length} matching resume{results.length !== 1 ? 's' : ''}
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {results.map((result, index) => (
              <motion.div
                key={result.resume_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                className="glass rounded-2xl p-6 hover:shadow-xl transition-all duration-300 hover:scale-105"
              >
                {/* Header with Score */}
                <div className="flex justify-between items-start mb-4">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3 mb-2">
                      <span className="text-lg font-semibold">#{index + 1}</span>
                      <div className="flex items-center space-x-2">
                        <Star className="w-5 h-5 text-yellow-500 fill-current" />
                        <span className={`font-bold ${getScoreColor(result.similarity_score)}`}>
                          {(result.similarity_score * 100).toFixed(1)}%
                        </span>
                        <span className="text-sm text-gray-400">
                          {getScoreLabel(result.similarity_score)}
                        </span>
                      </div>
                    </div>
                    <h3 className="font-medium text-lg">{result.filename}</h3>
                    <p className="text-sm text-gray-400">ID: {result.resume_id}</p>
                  </div>
                </div>

                {/* Metadata */}
                <div className="space-y-3 mb-4">
                  {result.skills && result.skills.length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-gray-300 mb-2">Skills</p>
                      <div className="flex flex-wrap gap-1">
                        {result.skills.map((skill, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-1 bg-purple-500 bg-opacity-20 text-purple-400 text-xs rounded-full"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    {result.location && (
                      <div className="flex items-center space-x-2">
                        <MapPin className="w-4 h-4 text-gray-400" />
                        <span>{result.location}</span>
                      </div>
                    )}
                    {result.years_experience && (
                      <div className="flex items-center space-x-2">
                        <Briefcase className="w-4 h-4 text-gray-400" />
                        <span>{result.years_experience} years</span>
                      </div>
                    )}
                  </div>
                  
                  <div className="text-sm text-gray-400">
                    Uploaded: {formatDate(result.upload_time)}
                  </div>
                </div>

                {/* Actions */}
                <div className="flex space-x-2">
                  <button
                    onClick={() => window.open(`${API_BASE}/resumes/${result.resume_id}/download`, '_blank')}
                    className="flex-1 btn-secondary flex items-center justify-center space-x-2"
                  >
                    <FileText className="w-4 h-4" />
                    <span>View Resume</span>
                  </button>
                  <button
                    className="flex-1 btn-primary flex items-center justify-center space-x-2"
                  >
                    <Star className="w-4 h-4" />
                    <span>Shortlist</span>
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      )}

      {/* No Results */}
      {!loading && jobDescription && results.length === 0 && (
        <div className="text-center py-12">
          <Search className="w-16 h-16 mx-auto mb-4 text-gray-600" />
          <p className="text-xl text-gray-400">No matching resumes found</p>
          <p className="text-gray-500 mt-2">
            Try adjusting your job description or filters
          </p>
        </div>
      )}
    </motion.div>
  );
}

export default SearchPage;
