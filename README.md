# jd_analyzer 

More Info:

FrontEnd:
	Domain:  Next.js
	Hosted platform : Vercel (free tier)
	Hosted URL : https://jd-analyzer-ten.vercel.app/
	Source code link (github): https://github.com/ayyoob-k-a/jd-analyzer

Backend : 
	Domain: Python/FastApi
	Docker image: https://hub.docker.com/r/ashkaraxx/jd-analyzer-backend
	Hosted Platform: Render (Free tier - 512MB RAM, 0.1 CPU)
	Hosted URL: https://jd-analyzer-backend-54rx.onrender.com
	Source code link (github): https://github.com/ashkarax/jd_analyzer
	
LLM: 
	Provider: groq (Free tier - token limit per day: 100k)
	Model: 	llama-3.3-70b-versatile
	
Application:
	functionalities:
		1. Single JD and Resume AI Analysis.
		1.1. Downloadable 'Tailored Resume Tips' PDF based on the analysis.
		2. Bulk JDs (min-2, max-3) and Resume match scores.
	Input Validations:
		JD input: min 50 chars, max 10k
		Bulk JDs: min 2 , max 3 nos
		File upload: 
			- File type - pdf only 
			- File size - min 1KB, max 5MB
