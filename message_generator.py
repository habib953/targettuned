import json
from typing import TypedDict
import google.generativeai as genai

genai.configure(api_key="AIzaSyBuv6sWIhhBUYd1F8Ahn50CPXPBvhqwfmU")

class GeneratedMessages(TypedDict):
    message_1: str
    message_2: str
    message_3: str

def generate_outreach_messages(
    company_analysis_data: str,
    service_offered: str,
    target_platform: str
) -> GeneratedMessages:
    """
    Generates 3 highly personalized outreach messages based on company analysis.
    
    Args:
        company_analysis_data: Data points or summary about the prospect's company.
        service_offered: The service or product you are pitching.
        target_platform: Examples: "Cold email", "LinkedIn message", "Instagram DM".
        
    Returns:
        A dictionary containing exactly 3 message variations.
    """
    
    system_prompt = (
        "You are an expert B2B copywriter and outreach specialist. "
        "Your primary goal is to generate highly personalized outreach messages "
        "for a specific target prospect.\n\n"
        "Message style requirements:\n"
        "- Short and concise\n"
        "- Natural conversational tone\n"
        "- Highly personalized based on the company analysis\n"
        "- Non-spammy value-driven approach\n"
        "- Professional yet approachable\n\n"
        "Output exactly 3 versions of the message.\n"
        "You must return the result strictly in JSON format matching the following structure:\n"
        "{\n"
        "  \"message_1\": \"...\",\n"
        "  \"message_2\": \"...\",\n"
        "  \"message_3\": \"...\"\n"
        "}"
    )

    user_prompt = (
        f"Generate 3 personalized outreach messages using the following inputs:\n\n"
        f"Target Platform: {target_platform}\n"
        f"Service Offered: {service_offered}\n"
        f"Company Analysis Data:\n{company_analysis_data}\n\n"
        "Guidelines by Platform:\n"
        "- Cold email: Professional, well-spaced, direct. Include a simple hook.\n"
        "- LinkedIn message: Conversational, networking-focused, concise.\n"
        "- Instagram DM: Casual, brief, engaging.\n\n"
        "Example Output format (e.g. for cold email):\n"
        "{\n"
        "  \"message_1\": \"Hi Ahmed,\\n\\nI checked your website and noticed your landing page loads slowly on mobile.\\n\\nWe recently helped a SaaS company improve their page speed and increase conversions by 35%.\\n\\nWould you be open to a quick audit?\",\n"
        "  \"message_2\": \"...\",\n"
        "  \"message_3\": \"...\"\n"
        "}\n\n"
        "Provide only the JSON object in your response."
    )

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        full_prompt = system_prompt + "\n\n" + user_prompt
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                temperature=0.7,
            )
        )
        
        result_content = response.text
        return json.loads(result_content)
    
    except Exception as e:
        print(f"Error generating messages: {e}")
        return {
            "message_1": "",
            "message_2": "",
            "message_3": ""
        }

# ==========================================
# EXAMPLE USAGE:
# ==========================================
if __name__ == "__main__":
    result = generate_outreach_messages(
        company_analysis_data="Company: Acme Corp. They do B2B SaaS for HR. Their website looks outdated and lacks clear call-to-actions.",
        service_offered="Website redesign and conversion rate optimization (CRO)",
        target_platform="LinkedIn message"
    )
    print(json.dumps(result, indent=2))
