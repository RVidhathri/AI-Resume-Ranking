import React, { useState, useCallback } from 'react';
import { motion } from 'framer-motion';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, X, Check, AlertCircle, Loader2 } from 'lucide-react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://127.0.0.1:8000/api';

function UploadPage() {
  const [files, setFiles] = useState([]);
  const [uploadResults, setUploadResults] = useState([]);
  const [location, setLocation] = useState('');
  const [yearsExperience, setYearsExperience] = useState('');
  const [isUploading, setIsUploading] = useState(false);

  const onDrop = useCallback((acceptedFiles) => {
    const newFiles = acceptedFiles.map(file => {
      // Validate file before adding
      if (file.size > 10 * 1024 * 1024) {
        console.error(`File ${file.name} is too large: ${(file.size / 1024 / 1024).toFixed(2)}MB`);
        return null;
      }
      
      const validTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'];
      if (!validTypes.includes(file.type) && !file.name.match(/\.(pdf|docx|txt)$/i)) {
        console.error(`File ${file.name} has invalid type: ${file.type}`);
        return null;
      }
      
      return {
        file,
        id: Math.random().toString(36).substr(2, 9),
        status: 'pending',
        result: null,
        error: null
      };
    }).filter(Boolean); // Remove null entries
    
    setFiles(prev => [...prev, ...newFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt']
    },
    maxSize: 10 * 1024 * 1024, // 10MB
  });

  const removeFile = (id) => {
    setFiles(prev => prev.filter(f => f.id !== id));
  };

  const retryUpload = async (fileId) => {
    const fileItem = files.find(f => f.id === fileId);
    if (!fileItem) return;

    // Reset file status to pending
    setFiles(prev => prev.map(f => 
      f.id === fileId 
        ? { ...f, status: 'pending', error: null }
        : f
    ));

    // Upload this single file
    setIsUploading(true);
    const updatedResults = [...uploadResults];

    try {
      const formData = new FormData();
      formData.append('file', fileItem.file);
      if (location) formData.append('location', location);
      if (yearsExperience) formData.append('years_experience', yearsExperience);

      const response = await axios.post(`${API_BASE}/resumes/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        timeout: 30000,
      });

      setFiles(prev => prev.map(f => 
        f.id === fileId 
          ? { ...f, status: 'completed', result: response.data }
          : f
      ));

      updatedResults.push({
        id: fileItem.id,
        filename: fileItem.file.name,
        status: 'success',
        data: response.data
      });

    } catch (error) {
      let errorMessage = 'Upload failed';
      
      if (error.response?.status === 400) {
        errorMessage = error.response?.data?.detail?.message || 
                      error.response?.data?.detail || 
                      'Invalid file format or corrupted file';
      } else if (error.response?.status === 409) {
        errorMessage = 'This resume already exists in the system';
      } else if (error.response?.status === 413) {
        errorMessage = 'File size exceeds 10MB limit';
      } else if (error.code === 'ECONNABORTED') {
        errorMessage = 'Upload timeout - please try again';
      } else {
        errorMessage = error.response?.data?.detail?.message || 
                    error.response?.data?.detail || 
                    error.message || 
                    'Upload failed';
      }
      
      setFiles(prev => prev.map(f => 
        f.id === fileId 
          ? { ...f, status: 'error', error: errorMessage }
          : f
      ));

      updatedResults.push({
        id: fileItem.id,
        filename: fileItem.file.name,
        status: 'error',
        error: errorMessage
      });
    }

    setUploadResults(updatedResults);
    setIsUploading(false);
  };

  const uploadFiles = async () => {
    if (files.length === 0) return;

    setIsUploading(true);
    const updatedResults = [...uploadResults];

    for (const fileItem of files) {
      if (fileItem.status !== 'pending') continue;

      // Mark file as uploading
      setFiles(prev => prev.map(f => 
        f.id === fileItem.id 
          ? { ...f, status: 'uploading' }
          : f
      ));

      try {
        const formData = new FormData();
        console.log('=== Frontend Upload Debug ===');
        console.log('File object:', fileItem.file);
        console.log('File name:', fileItem.file.name);
        console.log('File size:', fileItem.file.size);
        console.log('File type:', fileItem.file.type);
        console.log('Location:', location);
        console.log('Years Experience:', yearsExperience);
        
        formData.append('file', fileItem.file);
        if (location) formData.append('location', location);
        if (yearsExperience) formData.append('years_experience', yearsExperience);

        // Log FormData contents
        console.log('FormData contents:');
        for (let [key, value] of formData.entries()) {
          if (value instanceof File) {
            console.log(`  ${key}: File(${value.name}, ${value.size} bytes, ${value.type})`);
          } else {
            console.log(`  ${key}: ${value}`);
          }
        }

        const response = await axios.post(`${API_BASE}/resumes/upload`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
          timeout: 30000, // 30 second timeout
        });

        console.log('Upload response:', response.data);

        // Update file status
        setFiles(prev => prev.map(f => 
          f.id === fileItem.id 
            ? { ...f, status: 'completed', result: response.data }
            : f
        ));

        updatedResults.push({
          id: fileItem.id,
          filename: fileItem.file.name,
          status: 'success',
          data: response.data
        });

      } catch (error) {
        console.error('=== Upload Error Details ===');
        console.error('Error for file:', fileItem.file.name);
        console.error('Error object:', error);
        console.error('Error message:', error.message);
        console.error('Error response status:', error.response?.status);
        console.error('Error response data:', error.response?.data);
        console.error('Error response headers:', error.response?.headers);
        console.error('Full error config:', error.config);
        
        let errorMessage = 'Upload failed';
        
        if (error.response?.status === 400) {
          errorMessage = error.response?.data?.detail?.message || 
                        error.response?.data?.detail || 
                        'Invalid file format or corrupted file';
        } else if (error.response?.status === 409) {
          errorMessage = 'This resume already exists in the system';
        } else if (error.response?.status === 413) {
          errorMessage = 'File size exceeds 10MB limit';
        } else if (error.code === 'ECONNABORTED') {
          errorMessage = 'Upload timeout - please try again';
        } else {
          errorMessage = error.response?.data?.detail?.message || 
                      error.response?.data?.detail || 
                      error.message || 
                      'Upload failed';
        }
        
        console.error('Final error message:', errorMessage);
        
        setFiles(prev => prev.map(f => 
          f.id === fileItem.id 
            ? { ...f, status: 'error', error: errorMessage }
            : f
        ));

        updatedResults.push({
          id: fileItem.id,
          filename: fileItem.file.name,
          status: 'error',
          error: errorMessage
        });
      }

      // Add a small delay between uploads to prevent overwhelming the backend
      await new Promise(resolve => setTimeout(resolve, 500));
    }

    setUploadResults(updatedResults);
    setIsUploading(false);
  };

  const clearAll = () => {
    setFiles([]);
    setUploadResults([]);
  };

  const getFileIcon = (status) => {
    switch (status) {
      case 'completed':
        return <Check className="w-5 h-5 text-green-500" />;
      case 'error':
        return <AlertCircle className="w-5 h-5 text-red-500" />;
      case 'uploading':
        return <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />;
      default:
        return <FileText className="w-5 h-5 text-gray-400" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return 'border-green-500 bg-green-500 bg-opacity-10';
      case 'error':
        return 'border-red-500 bg-red-500 bg-opacity-10';
      case 'uploading':
        return 'border-blue-500 bg-blue-500 bg-opacity-10';
      default:
        return 'border-gray-600 bg-gray-600 bg-opacity-10';
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-8"
    >
      {/* Header */}
      <div className="text-center">
        <h1 className="text-4xl font-bold mb-4 gradient-text">Upload Resumes</h1>
        <p className="text-gray-400 text-lg">
          Upload multiple resumes in PDF, DOCX, or TXT format
        </p>
      </div>

      {/* Upload Form */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Dropzone */}
        <div className="lg:col-span-2">
          <div
            {...getRootProps()}
            className={`glass rounded-2xl p-8 text-center cursor-pointer transition-all duration-300 ${
              isDragActive ? 'border-purple-500 bg-purple-500 bg-opacity-10' : 'border-gray-600 hover:border-purple-400'
            }`}
          >
            <input {...getInputProps()} />
            <Upload className="w-16 h-16 mx-auto mb-4 text-purple-400" />
            <h3 className="text-xl font-semibold mb-2">
              {isDragActive ? 'Drop files here' : 'Drag & Drop Files'}
            </h3>
            <p className="text-gray-400 mb-4">or click to browse</p>
            <p className="text-sm text-gray-500">
              PDF, DOCX, TXT • Max 10MB each
            </p>
          </div>

          {/* File List */}
          {files.length > 0 && (
            <div className="mt-6 space-y-3">
              <div className="flex justify-between items-center">
                <h3 className="text-lg font-semibold">Files ({files.length})</h3>
                <button
                  onClick={clearAll}
                  className="text-gray-400 hover:text-red-400 transition-colors"
                >
                  Clear All
                </button>
              </div>
              
              {files.map(fileItem => (
                <motion.div
                  key={fileItem.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className={`glass rounded-lg p-4 flex items-center justify-between ${getStatusColor(fileItem.status)}`}
                >
                  <div className="flex items-center space-x-3">
                    {getFileIcon(fileItem.status)}
                    <div className="flex-1">
                      <p className="font-medium">{fileItem.file.name}</p>
                      <p className="text-sm text-gray-400">
                        {(fileItem.file.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                      {fileItem.error && (
                        <p className="text-xs text-red-400 mt-1">{fileItem.error}</p>
                      )}
                    </div>
                    <div className="flex items-center space-x-2">
                      {fileItem.status === 'error' && (
                        <button
                          onClick={() => retryUpload(fileItem.id)}
                          disabled={isUploading}
                          className="text-blue-400 hover:text-blue-300 transition-colors text-sm"
                        >
                          Retry
                        </button>
                      )}
                      <button
                        onClick={() => removeFile(fileItem.id)}
                        className="text-gray-400 hover:text-red-400 transition-colors"
                      >
                        <X className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Metadata Form */}
        <div className="space-y-6">
          <div className="glass rounded-2xl p-6">
            <h3 className="text-lg font-semibold mb-4">Metadata (Optional)</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">Location</label>
                <input
                  type="text"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="e.g., Bengaluru, San Francisco"
                  className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-2">Years of Experience</label>
                <input
                  type="number"
                  value={yearsExperience}
                  onChange={(e) => setYearsExperience(e.target.value)}
                  placeholder="e.g., 4"
                  min="0"
                  max="50"
                  className="w-full px-4 py-3 rounded-lg bg-black bg-opacity-50 border border-gray-600 focus:border-purple-500 focus:outline-none transition-colors"
                />
              </div>
            </div>

            <button
              onClick={uploadFiles}
              disabled={files.length === 0 || isUploading}
              className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isUploading ? (
                <div className="flex items-center justify-center space-x-2">
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span>Uploading...</span>
                </div>
              ) : (
                `Upload ${files.length} File${files.length > 1 ? 's' : ''}`
              )}
            </button>
          </div>

          {/* Results Summary */}
          {uploadResults.length > 0 && (
            <div className="glass rounded-2xl p-6">
              <h3 className="text-lg font-semibold mb-4">Upload Summary</h3>
              <div className="space-y-2">
                {uploadResults.map(result => (
                  <div
                    key={result.id}
                    className={`p-3 rounded-lg flex items-center space-x-2 ${
                      result.status === 'success' ? 'bg-green-500 bg-opacity-20' : 'bg-red-500 bg-opacity-20'
                    }`}
                  >
                    {result.status === 'success' ? (
                      <Check className="w-4 h-4 text-green-500" />
                    ) : (
                      <AlertCircle className="w-4 h-4 text-red-500" />
                    )}
                    <span className="text-sm">{result.filename}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}

export default UploadPage;
