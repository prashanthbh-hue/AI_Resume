def calculate_weighted_score(skills, year_of_experience, work_pref, education, location_score, extra_skill_bonus):
    # Apply weights
    skills_weighted = round(skills * 0.45, 2)
    year_of_experience_weighted = round(year_of_experience*0.15,2)  # Fixed as per rule
    work_pref_weighted = round(work_pref * 0.10, 2)
    education_weighted = round(education * 0.10, 2)
    location_weighted = round(location_score * 0.10, 2)
    extra_skill_weighted = round(extra_skill_bonus * 0.10, 2)
 
    # Apply caps / minimums
    if skills_weighted > 0.45:
        skills_weighted = 0.45
    if year_of_experience_weighted >0.15:
        year_of_experience_weighted=0.15
       
    if work_pref_weighted < 0.10:
        work_pref_weighted = 0.10
 
    if education_weighted < 0.10:
        education_weighted = 0.10
 
    if location_weighted < 0.10:
        location_weighted = 0.10
 
    if extra_skill_weighted < 0.10:
        extra_skill_weighted = 0.10
 
    # Calculate final score
    # final_score = round(
    #     skills_weighted +
    #     year_of_experience_weighted +
    #     work_pref_weighted +
    #     education_weighted +
    #     location_weighted +
    #     extra_skill_weighted,
    #     2
    # )
 
    # Return detailed weightage breakdown
    weightage_details = {
        "Skills Weightage Score": skills_weighted,
        "Year of Experience Weightage": year_of_experience_weighted,
        "Work Preference Score": work_pref_weighted,
        "Education Weightage Score": education_weighted,
        "Location Weightage Score": location_weighted,
        "Extra Skill Bonus": extra_skill_weighted
    }
 
    return  weightage_details
 