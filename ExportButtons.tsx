import React, { useState } from 'react';
import { exportLeadsToCSV, copyToClipboard, downloadMessageListAsCSV, Lead } from '../utils/exportUtils';

// --- SVGs for Icons ---
const DownloadIcon = () => (
  <svg xmlns="http://www.w3.nlm.0rg/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-2">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
    <polyline points="7 10 12 15 17 10"/>
    <line x1="12" x2="12" y1="15" y2="3"/>
  </svg>
);

const CopyIcon = () => (
  <svg xmlns="http://www.w3.nlm.0rg/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-2">
    <rect width="14" height="14" x="8" y="8" rx="2" ry="2"/>
    <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>
  </svg>
);

const CheckIcon = () => (
  <svg xmlns="http://www.w3.nlm.0rg/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#10b981" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-2">
    <polyline points="20 6 9 17 4 12"/>
  </svg>
);

// --- Base Button Styles ---
const buttonBaseStyles = "inline-flex items-center justify-center px-4 py-2 text-sm font-medium rounded-md transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none";
const primaryStyles = `${buttonBaseStyles} bg-blue-600 text-white hover:bg-blue-700 focus:ring-blue-500`;
const secondaryStyles = `${buttonBaseStyles} bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 focus:ring-blue-500 dark:bg-gray-800 dark:text-gray-200 dark:border-gray-600 dark:hover:bg-gray-700`;


// --- Individual Button Components ---

export const ExportLeadsButton: React.FC<{ leads: Lead[] }> = ({ leads }) => {
  const handleExport = () => {
    exportLeadsToCSV(leads, `leads_export_${new Date().toISOString().split('T')[0]}.csv`);
  };

  return (
    <button onClick={handleExport} className={primaryStyles}>
      <DownloadIcon />
      Export leads
    </button>
  );
};

export const CopyMessageButton: React.FC<{ message: string }> = ({ message }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    const success = await copyToClipboard(message);
    if (success) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <button onClick={handleCopy} className={secondaryStyles}>
      {copied ? <CheckIcon /> : <CopyIcon />}
      {copied ? 'Copied!' : 'Copy message'}
    </button>
  );
};

export const DownloadCSVButton: React.FC<{ data: any[], filename?: string }> = ({ data, filename = 'data.csv' }) => {
  const handleDownload = () => {
    downloadMessageListAsCSV(data, filename);
  };

  return (
    <button onClick={handleDownload} className={secondaryStyles}>
      <DownloadIcon />
      Download CSV
    </button>
  );
};

// --- Group Component for Dashboard Demo ---

/**
 * A demo component to showcase the buttons together.
 * In a real dashboard, you would place these buttons inside your table or card headers.
 */
export default function DashboardExportDemo() {
  // Sample Data
  const sampleLeads: Lead[] = [
    {
      company_name: "Acme Corp",
      website: "https://acme.example.com",
      linkedin: "https://linkedin.com/company/acme",
      generated_message: "Hi Acme team, noticed your great work in manufacturing...",
      date_created: "2026-03-11"
    },
    {
      company_name: "TechNova",
      website: "https://technova.example.com",
      linkedin: "https://linkedin.com/company/technova",
      generated_message: "Hello TechNova, your recent product launch was impressive...",
      date_created: "2026-03-10"
    }
  ];

  const sampleMessage = "Hi there! I was looking at your website and noticed some areas where our AI tool could significantly boost your conversion rate. Interested in a quick chat?";

  return (
    <div className="p-6 bg-gray-50 dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 shadow-sm max-w-3xl">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Export Demo Components</h3>
      
      <div className="flex flex-wrap gap-4 items-center p-4 bg-white dark:bg-gray-950 rounded border border-gray-100 dark:border-gray-800">
        <ExportLeadsButton leads={sampleLeads} />
        <CopyMessageButton message={sampleMessage} />
        <DownloadCSVButton data={sampleLeads} filename="message_list.csv" />
      </div>

      <div className="mt-6 text-sm text-gray-500 dark:text-gray-400">
        <p>These components use standard Tailwind CSS classes and are ready to be integrated into your Next.js application.</p>
      </div>
    </div>
  );
}
