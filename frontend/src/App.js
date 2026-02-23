import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Upload, FileText, Search } from 'lucide-react';

import UploadPage from './pages/UploadPage';
import ResumeListPage from './pages/ResumeListPage';
import SearchPage from './pages/SearchPage';
import './index.css';

function App() {
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Simulate initial loading
    const timer = setTimeout(() => setLoading(false), 1500);
    return () => clearTimeout(timer);
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-black flex items-center justify-center">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
          className="w-16 h-16 border-4 border-purple-500 border-t-transparent rounded-full"
        />
      </div>
    );
  }

  return (
    <Router 
      future={{ 
        v7_startTransition: true,
        v7_relativeSplatPath: true 
      }}
    >
      <div className="min-h-screen bg-black text-white">
        <motion.nav
          initial={{ y: -100 }}
          animate={{ y: 0 }}
          className="glass-dark sticky top-0 z-50 px-6 py-4"
        >
          <div className="max-w-7xl mx-auto flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
                <FileText className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-2xl font-bold gradient-text">Resume Matcher</h1>
            </div>
            <div className="flex items-center space-x-6">
              <a
                href="/upload"
                className="flex items-center space-x-2 hover:text-purple-400 transition-colors"
              >
                <Upload className="w-5 h-5" />
                <span>Upload</span>
              </a>
              <a
                href="/resumes"
                className="flex items-center space-x-2 hover:text-purple-400 transition-colors"
              >
                <FileText className="w-5 h-5" />
                <span>Resumes</span>
              </a>
              <a
                href="/search"
                className="flex items-center space-x-2 hover:text-purple-400 transition-colors"
              >
                <Search className="w-5 h-5" />
                <span>Search</span>
              </a>
            </div>
          </div>
        </motion.nav>

        <main className="max-w-7xl mx-auto px-6 py-8">
          <Routes>
            <Route path="/" element={<UploadPage />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/resumes" element={<ResumeListPage />} />
            <Route path="/search" element={<SearchPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
