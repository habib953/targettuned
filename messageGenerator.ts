import OpenAI from "openai";

// Initialize OpenAI client
// Ensure you have process.env.OPENAI_API_KEY set
const openai = new OpenAI();

export interface MessageGeneratorParams {
  companyAnalysisData: string; // Could be a JSON string of scraped data
  serviceOffered: string;
  targetPlatform: "Cold email" | "LinkedIn message" | "Instagram DM";
}

export interface GeneratedMessages {
  message_1: string;
  message_2: string;
  message_3: string;
}

/**
 * AI Message Generator for the AI Outreach Personalizer SaaS.
 * 
 * @param params The input data for outreach personalization
 * @returns A promise that resolves to exactly 3 personalized messages
 */
export async function generateOutreachMessages(
  params: MessageGeneratorParams
): Promise<GeneratedMessages | null> {
  const systemPrompt = `You are an expert B2B copywriter and outreach specialist.
Your goal is to generate highly personalized outreach messages for a specific target prospect.

Message style requirements:
- Short
- Natural
- Personalized
- Non-spammy
- Professional

Output exactly 3 versions of the message.
You must return the result strictly in JSON format matching the following structure:
{
  "message_1": "...",
  "message_2": "...",
  "message_3": "..."
}`;

  const userPrompt = `Generate 3 personalized outreach messages using the following inputs:

Target Platform: ${params.targetPlatform}
Service Offered: ${params.serviceOffered}
Company Analysis Data: 
${params.companyAnalysisData}

Remember to adapt the tone slightly for the platform:
- Cold email: Professional, well-spaced, direct.
- LinkedIn message: Conversational, networking-focused, concise.
- Instagram DM: Casual, brief, engaging.

Example output style:
{
  "message_1": "Hi Ahmed,\\n\\nI checked your website and noticed your landing page loads slowly on mobile.\\n\\nWe recently helped a SaaS company improve their page speed and increase conversions by 35%.\\n\\nWould you be open to a quick audit?",
  "message_2": "...",
  "message_3": "..."
}

Provide only the JSON object in your response.`;

  try {
    const response = await openai.chat.completions.create({
      model: "gpt-4o", // or "gpt-3.5-turbo", "claude-3-haiku", etc.
      response_format: { type: "json_object" }, // Ensures JSON output
      temperature: 0.7, // Balances creativity with structure
      messages: [
        { role: "system", content: systemPrompt },
        { role: "user", content: userPrompt },
      ],
    });

    const result = response.choices[0].message.content;
    if (!result) throw new Error("No content generated");

    return JSON.parse(result) as GeneratedMessages;
  } catch (error) {
    console.error("Error generating outreach messages:", error);
    return null;
  }
}

// ==========================================
// EXAMPLE USAGE:
// ==========================================
/*
async function test() {
  const result = await generateOutreachMessages({
    companyAnalysisData: "Company: Acme Corp. They do B2B SaaS for HR. Their website looks outdated and lacks clear call-to-actions. Blog hasn't been updated since 2022.",
    serviceOffered: "Website redesign and conversion rate optimization (CRO)",
    targetPlatform: "LinkedIn message"
  });
  console.log(result);
}

test();
*/
