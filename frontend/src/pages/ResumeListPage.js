import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { FileText, Download, Eye, ChevronLeft, ChevronRight, Filter, Loader2 } from 'lucide-react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://127.0.0.1:8000/api';

function ResumeListPage() {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchTerm, setSearchTerm] = useState('');

  const fetchResumes = async (page = 1, status = 'all') => {
    try {
      setLoading(true);
      const params = new URLSearchParams({
        page: page.toString(),
        per_page: '20',
      });
      
      if (status !== 'all') {
        params.append('status', status);
      }

      const response = await axios.get(`${API_BASE}/resumes/?${params}`);
      setResumes(response.data.resumes);
      setTotalPages(Math.ceil(response.data.total / response.data.per_page));
    } catch (error) {
      console.error('Failed to fetch resumes:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResumes(currentPage, statusFilter);
  }, [currentPage, statusFilter]);

  const getStatusColor = (status) => {
    switch (status) {
      case 'processed':
        return 'bg-green-500 bg-opacity-20 text-green-400 border-green-500';
      case 'failed':
        return 'bg-red-500 bg-opacity-20 text-red-400 border-red-500';
      case 'duplicate':
        return 'bg-yellow-500 bg-opacity-20 text-yellow-400 border-yellow-500';
      default:
        return 'bg-gray-500 bg-opacity-20 text-gray-400 border-gray-500';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'processed':
        return '✓';
      case 'failed':
        return '✗';
      case 'duplicate':
        return '⚠';
      default:
        return '○';
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const filteredResumes = resumes.filter(resume =>
    resume.filename.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (resume.skills && resume.skills.some(skill => skill.toLowerCase().includes(searchTerm.toLowerCase())))
  );

  const handlePageChange = (page) => {
    setCurrentPage(page);
  };

  const handleStatusFilter = (status) => {
    setStatusFilter(status);
    setCurrentPage(1);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold mb-2 gradient-text">Resume Database</h1>
          <p className="text-gray-400">
            {resumes.length} resume{resumes.length !== 1 ? 's' : ''} found
          </p>
        </div>
        
        <div className="flex items-center space-x-4">
          <div className="relative">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search resumes..."
              className="pl-10 pr-4 py-2 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
            />
            <Filter className="w-5 h-5 absolute left-3 top-2.5 text-gray-400" />
          </div>
        </div>
      </div>

      {/* Status Filters */}
      <div className="flex flex-wrap gap-2">
        {['all', 'processed', 'failed', 'duplicate'].map(status => (
          <button
            key={status}
            onClick={() => handleStatusFilter(status)}
            className={`px-4 py-2 rounded-lg transition-all duration-300 ${
              statusFilter === status
                ? 'btn-primary'
                : 'btn-secondary'
            }`}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </button>
        ))}
      </div>

      {/* Loading State */}
      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-purple-500" />
        </div>
      ) : (
        <>
          {/* Resume Grid */}
          {filteredResumes.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="w-16 h-16 mx-auto mb-4 text-gray-600" />
              <p className="text-xl text-gray-400">No resumes found</p>
              <p className="text-gray-500 mt-2">
                {searchTerm ? 'Try a different search term' : 'Upload some resumes to get started'}
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredResumes.map((resume, index) => (
                <motion.div
                  key={resume.resume_id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="glass rounded-2xl p-6 hover:shadow-xl transition-all duration-300 hover:scale-105"
                >
                  {/* Header */}
                  <div className="flex justify-between items-start mb-4">
                    <div className="flex-1">
                      <h3 className="font-semibold text-lg mb-1 truncate">{resume.filename}</h3>
                      <p className="text-sm text-gray-400">{formatDate(resume.upload_time)}</p>
                    </div>
                    <div className={`px-2 py-1 rounded-full text-xs font-medium border ${getStatusColor(resume.status)}`}>
                      <span className="mr-1">{getStatusIcon(resume.status)}</span>
                      {resume.status}
                    </div>
                  </div>

                  {/* Metadata */}
                  <div className="space-y-3 mb-4">
                    {resume.skills && resume.skills.length > 0 && (
                      <div>
                        <p className="text-sm font-medium text-gray-300 mb-2">Skills</p>
                        <div className="flex flex-wrap gap-1">
                          {resume.skills.slice(0, 5).map((skill, idx) => (
                            <span
                              key={idx}
                              className="px-2 py-1 bg-purple-500 bg-opacity-20 text-purple-400 text-xs rounded-full"
                            >
                              {skill}
                            </span>
                          ))}
                          {resume.skills.length > 5 && (
                            <span className="px-2 py-1 bg-gray-500 bg-opacity-20 text-gray-400 text-xs rounded-full">
                              +{resume.skills.length - 5}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                    
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      {resume.years_experience && (
                        <div>
                          <p className="text-gray-400">Experience</p>
                          <p className="font-medium">{resume.years_experience} years</p>
                        </div>
                      )}
                      {resume.location && (
                        <div>
                          <p className="text-gray-400">Location</p>
                          <p className="font-medium">{resume.location}</p>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex space-x-2">
                    <button
                      onClick={() => window.open(`${API_BASE}/resumes/${resume.resume_id}`, '_blank')}
                      className="flex-1 btn-secondary flex items-center justify-center space-x-2"
                    >
                      <Eye className="w-4 h-4" />
                      <span>View</span>
                    </button>
                    <button
                      onClick={() => {
                        // Download functionality would need a download endpoint
                        alert('Download functionality coming soon!');
                      }}
                      className="flex-1 btn-secondary flex items-center justify-center space-x-2"
                    >
                      <Download className="w-4 h-4" />
                      <span>Download</span>
                    </button>
                  </div>
                </motion.div>
              ))}
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex justify-center items-center space-x-4 mt-8">
              <button
                onClick={() => handlePageChange(currentPage - 1)}
                disabled={currentPage === 1}
                className="p-2 rounded-lg glass hover:bg-white hover:bg-opacity-10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              
              <div className="flex space-x-2">
                {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                  const page = i + 1;
                  return (
                    <button
                      key={page}
                      onClick={() => handlePageChange(page)}
                      className={`w-10 h-10 rounded-lg transition-all duration-300 ${
                        currentPage === page
                          ? 'btn-primary'
                          : 'btn-secondary'
                      }`}
                    >
                      {page}
                    </button>
                  );
                })}
              </div>
              
              <button
                onClick={() => handlePageChange(currentPage + 1)}
                disabled={currentPage === totalPages}
                className="p-2 rounded-lg glass hover:bg-white hover:bg-opacity-10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            </div>
          )}
        </>
      )}
    </motion.div>
  );
}

export default ResumeListPage;
