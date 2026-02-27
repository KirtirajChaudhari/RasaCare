now here are some next tasks:-
1. just like patient profile, create the doctor profile. but the doctor profile should contain only name, contact details, gender.
2. patient Log Adherence and daily plan options are waste. we dont need them. so remove those. the functions for patient portal is just to see the prescribed diet chaart.
3. also, the patient while creating the account shouold be asked about the dob and gender.
4. for doctor, in the patients tab, the doctor should be able to take the inputs to identify the prakriti of the patient. Exclusively use ML for this task. 
5. the last visit option is to be updated respective to the actual date and time of the moment when the doctor either updates the particular patient's diet plan or any update in the patient profile is done by the doctor.
6. in the herbs and recipies tab, after going in it, there should be the herbs dataset which i will either give path of or similar.
7. in diet generator:-
i am planning to have the following methodology.
the patient's prominant dosha/ prakriti shall be analysed using ML based on the dcotor's entry about his conditions and all the terms mentioned in the form. now, what we are going to do is have SOME predefined templates for common diseases and the doshas. so that, again using ML the accurate and relevant diet chart template is going to popup or appear infront of doctor to be assigned to the patient. and as the system claims to provide "personalised diet chart", the doctor shall edit it according to patient's profile. although we are going to frame the diet chart recommendations accordingly using ML itself. which means there shall be 2 options in front of doctor. the aiml made diet chart and the template based diet chart. he can edit both of them accordingly. this approach gives a better platform to the doctor, as per my thought.

````

updates:-

now here are some next tasks:-
1. just like patient profile, create the doctor profile. but the doctor profile should contain only name, contact details, gender.
2. patient Log Adherence and daily plan options are waste. we dont need them. so remove those. the functions for patient portal is just to see the prescribed diet chaart.
3. also, the patient while creating the account should be asked about the dob and gender. although there's the edit option for it later in the profile.
4. for doctor, in the patients tab, the doctor should be able to take the inputs to identify the prakriti of the patient. Exclusively use ML for this task. 
5. the last visit option is to be updated respective to the actual date and time of the moment when the doctor either updates the particular patient's diet plan or any update in the patient profile is done by the doctor.
6. create the doctor profile dashboard and then in it give the option to edit the info.
7. create the patient profile dashboard and then in it give the option to edit the info. remove the options of Entering info about Prakriti and Vikriti from patient's portal. it is something that the ml model shall identify based on doctor's input for the particular individual patient.
8. whenever i input any information the color is light and gray, unable to see. solve it.


now help me with these by neatly rephrasing them into respective explanation and prompts for the antigravity for each individual task.

`````

update the ui such that the profile information is shown in a data card with a pencil type icon to edit it. after editing, the information is updated and shown in the data card again. cuz right now as i open the dashboard, the edit option is active and the updated information is not logged or stored.

````````

A. patient profiling:-
    1. patient profile dashboard information after update should be stored permanently and visible to doctor when clicked on the patient id or profile.
    2. 

`````````

1.This rewritten questionnaire maps each option to a primary Dosha (Vata, Pitta, or Kapha). Each selection adds +1 score to the mapped Dosha, enabling automated patient profiling via a simple rule engine for personalised diet plans in the SIH25024 system.

Question 1: Body Frame
•	Thin, lean, underweight → Vata (+1)
•	Medium, proportionate, muscular → Balanced (0)
•	Broad, heavy, well-built → Kapha (+1)
•	Mixed / Variable → Vata (+1)
Question 2: Body Weight Trend
•	Difficult to gain weight → Vata (+1)
•	Stable with minor fluctuations → Balanced (0)
•	Easy weight gain, difficult to lose → Kapha (+1)
•	Seasonal changes → Vata (+1)
Question 3: Skin Texture
•	Dry, rough, cracked → Vata (+1)
•	Warm, soft, oily, acne prone → Pitta (+1)
•	Thick, oily, smooth, cold → Kapha (+1)
•	Combination skin → Vata (+1)
Question 4: Skin Color / Complexion
•	Dusky, uneven → Vata (+1)
•	Fair, reddish, yellowish → Pitta (+1)
•	Whitish, pale, glowing → Kapha (+1)
•	Mixed complexion → Vata (+1)
Question 5: Hair Quality
•	Dry, frizzy, thin → Vata (+1)
•	Soft, fine, early greying → Pitta (+1)
•	Thick, oily, lustrous → Kapha (+1)
•	Normal → Balanced (0)
Question 6: Appetite Pattern
•	Irregular, variable → Vata (+1)
•	Strong, sharp hunger → Pitta (+1)
•	Slow, steady, less hunger → Kapha (+1)
•	Season dependent → Vata (+1)
Question 7: Digestive Capacity
•	Gas, bloating, constipation → Vata (+1)
•	Acidity, loose stools, burning → Pitta (+1)
•	Heaviness, sluggish digestion → Kapha (+1)
•	Occasional disturbance → Balanced (0)
Question 8: Food Quantity Preference
•	Small & irregular meals → Vata (+1)
•	Large meals regularly → Pitta (+1)
•	Small quantity sufficient → Kapha (+1)
•	Variable → Vata (+1)
Question 9: Taste Preference
•	Sweet, sour, salty → Kapha (+1)
•	Sweet, bitter, astringent → Vata (+1)
•	Pungent, bitter, astringent → Pitta (+1)
•	All tastes equally → Balanced (0)
Question 10: Thirst Pattern
•	Irregular thirst → Vata (+1)
•	Excessive thirst → Pitta (+1)
•	Low thirst → Kapha (+1)
•	Moderate → Balanced (0)
Question 11: Bowel Habit
•	Hard stools, irregular → Vata (+1)
•	Soft, frequent stools → Pitta (+1)
•	Regular but sluggish → Kapha (+1)
•	Normal → Balanced (0)
Question 12: Sweating
•	Minimal sweating → Vata (+1)
•	Profuse with odor → Pitta (+1)
•	Moderate, no odor → Kapha (+1)
•	Seasonal → Vata (+1)
Question 13: Sleep Pattern
•	Light, disturbed → Vata (+1)
•	Moderate, interrupted → Pitta (+1)
•	Deep, prolonged → Kapha (+1)
•	Normal → Balanced (0)
Question 14: Energy Levels
•	Quick exhaustion → Vata (+1)
•	High intensity → Pitta (+1)
•	Steady & enduring → Kapha (+1)
•	Variable → Vata (+1)
Question 15: Mental Activity
•	Creative, restless → Vata (+1)
•	Sharp, focused → Pitta (+1)
•	Calm, stable → Kapha (+1)
•	Balanced → Balanced (0)
Question 16: Emotional Response
•	Fear, anxiety → Vata (+1)
•	Anger, impatience → Pitta (+1)
•	Attachment, calmness → Kapha (+1)
•	Balanced emotions → Balanced (0)
Question 17: Speech Pattern
•	Fast, excessive → Vata (+1)
•	Sharp, commanding → Pitta (+1)
•	Slow, soft → Kapha (+1)
•	Normal → Balanced (0)
Question 18: Climate Tolerance
•	Cold intolerant → Vata (+1)
•	Heat intolerant → Pitta (+1)
•	Cold & damp intolerant → Kapha (+1)
•	Adaptable → Balanced (0)
Question 19: Disease Susceptibility
•	Joint pain, insomnia → Vata (+1)
•	Skin & acidity disorders → Pitta (+1)
•	Obesity, diabetes → Kapha (+1)
•	Rarely ill → Balanced (0)
Question 20: Post-Meal Response
•	Gas, discomfort → Vata (+1)
•	Burning, acidity → Pitta (+1)
•	Heaviness, lethargy → Kapha (+1)
•	Comfortable → Balanced (0)
Implementation Note
Sum Vata/Pitta/Kapha scores post-assessment (max 20 per Dosha). Profile as dominant Dosha(s) (e.g., Vata >12), then map to SIH25024 nutrient-optimized diets balancing aggravating Doshas using linked KG datasets like Ayurkosh/GRAYU.

2. features in "Doshas for Vata Pitta and Kapha"
Body Frame	
Type of Hair	
Color of Hair	Skin	
Complexion	
Body Weight	
Nails	
Size and Color of the Teeth	
Pace of Performing Work	
Mental Activity	
Memory	
Sleep Pattern	
Weather Conditions	
Reaction under Adverse Situations	
Mood	
Eating Habit	
Hunger	
Body Temperature	
Joints	
Nature	
Body Energy	
Quality of Voice	
Dreams	
Social Relations	
Body Odor

```````


so the current state is:-
patient creates account, the rc-id is given to doctor to add that patient in his portal. now, the doctor is going to take the inputs and based on those inputs, the prakriti is going to be decided for the patient. the dataset named "Doshas for Vata Pitta and Kapha" which I uploaded earlier has the given feature (columns) and the questionnaire to be actually used in the input feild of docto's input for patient, the prakriti200 dataset. based on these 3 factors, the dosha prakriti is to be decided for the patient. 
features in "Doshas for Vata Pitta and Kapha"
Body Frame	
Type of Hair	
Color of Hair	Skin	
Complexion	
Body Weight	
Nails	
Size and Color of the Teeth	
Pace of Performing Work	
Mental Activity	
Memory	
Sleep Pattern	
Weather Conditions	
Reaction under Adverse Situations	
Mood	
Eating Habit	
Hunger	
Body Temperature	
Joints	
Nature	
Body Energy	
Quality of Voice	
Dreams	
Social Relations	
Body Odor
 
This rewritten questionnaire maps each option to a primary Dosha (Vata, Pitta, or Kapha). Each selection adds +1 score to the mapped Dosha, enabling automated patient profiling via a simple rule engine for personalised diet plans in the SIH25024 system.

Question 1: Body Frame
•	Thin, lean, underweight → Vata (+1)
•	Medium, proportionate, muscular → Balanced (0)
•	Broad, heavy, well-built → Kapha (+1)
•	Mixed / Variable → Vata (+1)
Question 2: Body Weight Trend
•	Difficult to gain weight → Vata (+1)
•	Stable with minor fluctuations → Balanced (0)
•	Easy weight gain, difficult to lose → Kapha (+1)
•	Seasonal changes → Vata (+1)
Question 3: Skin Texture
•	Dry, rough, cracked → Vata (+1)
•	Warm, soft, oily, acne prone → Pitta (+1)
•	Thick, oily, smooth, cold → Kapha (+1)
•	Combination skin → Vata (+1)
Question 4: Skin Color / Complexion
•	Dusky, uneven → Vata (+1)
•	Fair, reddish, yellowish → Pitta (+1)
•	Whitish, pale, glowing → Kapha (+1)
•	Mixed complexion → Vata (+1)
Question 5: Hair Quality
•	Dry, frizzy, thin → Vata (+1)
•	Soft, fine, early greying → Pitta (+1)
•	Thick, oily, lustrous → Kapha (+1)
•	Normal → Balanced (0)
Question 6: Appetite Pattern
•	Irregular, variable → Vata (+1)
•	Strong, sharp hunger → Pitta (+1)
•	Slow, steady, less hunger → Kapha (+1)
•	Season dependent → Vata (+1)
Question 7: Digestive Capacity
•	Gas, bloating, constipation → Vata (+1)
•	Acidity, loose stools, burning → Pitta (+1)
•	Heaviness, sluggish digestion → Kapha (+1)
•	Occasional disturbance → Balanced (0)
Question 8: Food Quantity Preference
•	Small & irregular meals → Vata (+1)
•	Large meals regularly → Pitta (+1)
•	Small quantity sufficient → Kapha (+1)
•	Variable → Vata (+1)
Question 9: Taste Preference
•	Sweet, sour, salty → Kapha (+1)
•	Sweet, bitter, astringent → Vata (+1)
•	Pungent, bitter, astringent → Pitta (+1)
•	All tastes equally → Balanced (0)
Question 10: Thirst Pattern
•	Irregular thirst → Vata (+1)
•	Excessive thirst → Pitta (+1)
•	Low thirst → Kapha (+1)
•	Moderate → Balanced (0)
Question 11: Bowel Habit
•	Hard stools, irregular → Vata (+1)
•	Soft, frequent stools → Pitta (+1)
•	Regular but sluggish → Kapha (+1)
•	Normal → Balanced (0)
Question 12: Sweating
•	Minimal sweating → Vata (+1)
•	Profuse with odor → Pitta (+1)
•	Moderate, no odor → Kapha (+1)
•	Seasonal → Vata (+1)
Question 13: Sleep Pattern
•	Light, disturbed → Vata (+1)
•	Moderate, interrupted → Pitta (+1)
•	Deep, prolonged → Kapha (+1)
•	Normal → Balanced (0)
Question 14: Energy Levels
•	Quick exhaustion → Vata (+1)
•	High intensity → Pitta (+1)
•	Steady & enduring → Kapha (+1)
•	Variable → Vata (+1)
Question 15: Mental Activity
•	Creative, restless → Vata (+1)
•	Sharp, focused → Pitta (+1)
•	Calm, stable → Kapha (+1)
•	Balanced → Balanced (0)
Question 16: Emotional Response
•	Fear, anxiety → Vata (+1)
•	Anger, impatience → Pitta (+1)
•	Attachment, calmness → Kapha (+1)
•	Balanced emotions → Balanced (0)
Question 17: Speech Pattern
•	Fast, excessive → Vata (+1)
•	Sharp, commanding → Pitta (+1)
•	Slow, soft → Kapha (+1)
•	Normal → Balanced (0)
Question 18: Climate Tolerance
•	Cold intolerant → Vata (+1)
•	Heat intolerant → Pitta (+1)
•	Cold & damp intolerant → Kapha (+1)
•	Adaptable → Balanced (0)
Question 19: Disease Susceptibility
•	Joint pain, insomnia → Vata (+1)
•	Skin & acidity disorders → Pitta (+1)
•	Obesity, diabetes → Kapha (+1)
•	Rarely ill → Balanced (0)
Question 20: Post-Meal Response
•	Gas, discomfort → Vata (+1)
•	Burning, acidity → Pitta (+1)
•	Heaviness, lethargy → Kapha (+1)
•	Comfortable → Balanced (0)
Implementation Note
Sum Vata/Pitta/Kapha scores post-assessment (max 20 per Dosha). Profile as dominant Dosha(s) (e.g., Vata >12), then map to SIH25024 nutrient-optimized diets balancing aggravating Doshas using linked KG datasets like Ayurkosh/GRAYU.

prakriti200 dataset:-
Permalink: https://ieee-dataport.org//documents/prakriti200
DOI Link: https://dx.doi.org/10.21227/k748-f379
based on this information, tell me what algorithm and model to be used for the task. based on the dosha and prakriti, the diet shall be generated.