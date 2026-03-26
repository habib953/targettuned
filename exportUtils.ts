export interface Lead {
  company_name: string;
  website: string;
  linkedin: string;
  generated_message: string;
  date_created: string;
}

/**
 * Converts an array of objects to a CSV string.
 * @param data Array of objects to convert.
 * @param headers Optional custom headers. If not provided, keys of the first object are used.
 * @returns CSV formatted string.
 */
export function convertToCSV(data: any[], headers?: string[]): string {
  if (!data || !data.length) return "";

  const keys = headers || Object.keys(data[0]);
  const csvRows = [];

  // Add header row
  csvRows.push(keys.join(","));

  // Add data rows
  for (const row of data) {
    const values = keys.map((key) => {
      const val = row[key];
      const escaped = ("" + (val || "")).replace(/"/g, '""');
      return `"${escaped}"`;
    });
    csvRows.push(values.join(","));
  }

  return csvRows.join("\n");
}

/**
 * Triggers a download of a CSV file in the browser.
 * @param csvString The CSV content.
 * @param filename The desired filename (must include .csv extension).
 */
export function downloadCSV(csvString: string, filename: string) {
  const blob = new Blob([csvString], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  
  // For browsers that support object URLs
  if (link.download !== undefined) {
    const url = URL.createObjectURL(blob);
    link.setAttribute("href", url);
    link.setAttribute("download", filename);
    link.style.visibility = "hidden";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }
}

/**
 * Exports a list of leads to a CSV file.
 * @param leads Array of Lead objects.
 * @param filename Default 'leads.csv'
 */
export function exportLeadsToCSV(leads: Lead[], filename = "leads.csv") {
  const headers = ["company_name", "website", "linkedin", "generated_message", "date_created"];
  
  // Ensure we only export those specific fields in case extra data slipped in
  const formattedData = leads.map(lead => ({
    company_name: lead.company_name,
    website: lead.website,
    linkedin: lead.linkedin,
    generated_message: lead.generated_message,
    date_created: lead.date_created,
  }));

  const csvContent = convertToCSV(formattedData, headers);
  downloadCSV(csvContent, filename);
}

/**
 * Downloads a generic message list as a CSV.
 * @param messages Array of message objects.
 * @param filename Default 'message_list.csv'
 */
export function downloadMessageListAsCSV(messages: any[], filename = "message_list.csv") {
  const csvContent = convertToCSV(messages);
  downloadCSV(csvContent, filename);
}

/**
 * Copies a string to the system clipboard.
 * @param text The text to copy.
 * @returns Promise that resolves when successful.
 */
export async function copyToClipboard(text: string): Promise<boolean> {
  if (!navigator?.clipboard) {
    console.warn("Clipboard API not available");
    // Fallback? (Usually not needed in modern browsers over HTTPS)
    return false;
  }
  
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (err) {
    console.error("Failed to copy text: ", err);
    return false;
  }
}
