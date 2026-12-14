# Stage 1 valuation: points, FMV and the R14 verdict

Each season's features are cut at that season's auction date. The 2026 IPL season is held out for M4 and is never fitted or scored here (R6). A season is a verdict fold only when the model beats the baseline's Spearman; the 2025 fold is included in the verdict as R14 requires.

## Data

| Competition | Name | Matches | Player-match rows |
|---|---|---|---|
| ipl | Indian Premier League | 487 | 11277 |
| t20s | Men's T20 Internationals | 2843 | 62553 |
| sma | Syed Mushtaq Ali Trophy | 405 | 9045 |
| bbl | Big Bash League | 353 | 7814 |
| psl | Pakistan Super League | 243 | 5350 |
| cpl | Caribbean Premier League | 233 | 5127 |
| sat | SA20 | 130 | 2860 |
| ilt | International League T20 | 155 | 3651 |
| hnd | The Hundred | 201 | 4422 |
| ntb | Vitality Blast | 844 | 18570 |
| mlc | Major League Cricket | 109 | 2398 |

| Auction | Matched | Pool | Match rate |
|---|---|---|---|
| 2023 | 281 | 402 | 0.699 |
| 2024 | 240 | 332 | 0.723 |
| 2025 | 399 | 575 | 0.694 |
| 2026 | 215 | 369 | 0.583 |

## Strength factors

At the 2025 cutoff:

| Competition | Factor |
|---|---|
| bbl | 0.888 |
| cpl | 0.894 |
| hnd | 0.964 |
| ilt | 0.963 |
| ipl | 1.000 |
| mlc | 0.867 |
| ntb | 0.809 |
| psl | 0.836 |
| sat | 0.975 |
| sma | 0.673 |
| t20s | 0.958 |

## Per-season scores

| Season | Players | Share from prior | Model Spearman | Baseline Spearman | Hybrid Spearman |
|---|---|---|---|---|---|
| 2023 | 228 | 0.092 | 0.511 | 0.456 | 0.475 |
| 2024 | 224 | 0.054 | 0.492 | 0.512 | 0.495 |
| 2025 | 230 | 0.130 | 0.665 | 0.622 | 0.604 |

## Components

Per-match is the Spearman of predicted vs realised points per match on players who appeared. Matches is the mean absolute error against last-season appearances.

| Season | Per-match Spearman | Matches MAE | Baseline matches MAE |
|---|---|---|---|
| 2023 | 0.383 | 3.578 | 4.158 |
| 2024 | 0.196 | 3.597 | 4.107 |
| 2025 | 0.373 | 3.589 | 3.539 |

## Verdict

- **not usable**: The model does not beat the baseline in all three seasons (R18).
- **Served**: the baseline. The one hybrid candidate (remediation F4: last-season points per appearance times expected matches) does not beat it in all three seasons either.

## FMV rate

The rate is the median of price over predicted season points on 2023 and 2024 sold players with history. The 2025 mega auction is a diagnostic only.

| Source | Rate (lakh/point) | 2025 diagnostic |
|---|---|---|
| Model | 0.684 | 1.140 |
| Baseline | 1.124 | 1.664 |

## FMV curve

The served FMV is a curve, FMV = exp(a) * points^b, chosen by a rule fixed before scoring (remediation plan F2). linear is the rate above; power is a median regression of log price on log points; power_liquidity fits price divided by the auction's liquidity (lakh per open squad slot across the league) and multiplies it back. The error is the median absolute log(price / FMV) on the test auction's sold players with history. power_liquidity is chosen if it beats linear in both folds, then power, otherwise linear.

| Test year | Fitted on | linear | power | power_liquidity |
|---|---|---|---|---|
| 2023 | 2024 | 1.115 | 1.103 | 1.083 |
| 2024 | 2023 | 1.396 | 1.416 | 1.354 |
| 2025 (diagnostic) | 2023, 2024 | 0.844 | 0.877 | 0.813 |

Chosen: **power_liquidity**, refitted on 2023, 2024, 2026 for serving: a = -4.468, b = 0.772. An exponent below 1 means price per point falls as points rise, so the curve does not price stars above the flat rate. A median error of 1 is a factor of about e (2.7) either way: points explain price loosely, so ceilings should lean on the market price quantiles.

## Reading the numbers

A season has 220 to 230 scored players, so a fold's Spearman moves by a few hundredths with a handful of players. The match rate is the share of pool players linked to ball-by-ball history; unmatched players take the role prior and are flagged. Treat small gaps as noise.

## Appendix: unmatched pool players

**2023** (121):

Avinash Singh, Donovan Ferreira, Harpreet Bhatia, Upendra Singh Yadav, Nehal Wadhera, Abdul P A, Akash Vashisht, Bhagath Varma, Himanshu Sharma, Yudhvir Charak, Suyash Sharma, Shivam Singh, Mohit Rathee, Raghav Goyal, Prenelan Subrayen, Ashok Sharma, Kanwar Singh, Lone Muzaffar, Hemant Kumar, Ravi Sharma, Koushik Vasuki, Vasu Vats, Dev Lakra, Jitender Pal, Shubham Singh, Asad Jamil Ahmed, Aashish Bhatt, McKenny Clarke, Shubham Kapse, Gourav Koul, Raunak Kumar, Trilok Nag, Atal Bihari Rai, Rajeev Singh, Khizar Dafedar, Naman Dhir, Sahil Dhiwan, Sampark Gupta, Jordan Hermann, Divyaansh Saxena, Purnank Tyagi, Prince Yadav, Shubham Garhwal, Deepesh Nailwal, Arjun Rapria, Rajandeep Singh, Digvesh Singh, Prerit Dutta, Ramakrishna Ghosh, Shubhang Hegde, Ayaz Khan, Akul Pandove, Garv Sangwan, Sammar Gajjar, Rajneesh Gurbani, Aditya Sarvate, Sagar Solanki, Chethan L.R., Shoun Roger, Gerald Coetzee, Evan Jones, Suryansh Shedge, Ravi Kumar, Vyshak Vijay Kumar, S.Ajith Ram, Tejas Baroka, Matthew Breetzke, Rahul Gahlaut, Sudip Gharami, C. Hari Nishaanth, Tanay Thyagarajann, Sanjay Yadav, Ajitesh Guruswamy, Suresh Kumar, Anmol Malhotra, Robin Minz, Agniv Pan, Abishek Porel, Basit Bashir, Nandre Burger, Waseem Khanday, Ravi Kiran Majeti, Lukman Hussain Meriwala, Ankit Singh Rajpoot, Prithviraj Yarra, Mushtaq Beg, Rocky Bhasker, Sanjith Devaraj, Allah Mohammad, Bhuwan Rohilla, Aman Sharma, Anirudh Balachander, Gourav Choudhary, Saurav Chuahan, Arman Jaffer, Ayush Pandey, Sanjay Ramaswamy, Siddharth Yadav, Prayas Barman, B. Surya, Connor Esterhuizen, Mohd Arslan Khan, Mamidi Krishna, Fazil Makaya, Ateev Saini, Yashovardhan Singh, Ottneil Baartman, Gurnoor Singh Brar, Shahrukh Dar, Venkatesh Muralidhara, Aniket Choudhary, Christiaan Jonker, Pathum Nissaanka, Dhananjaya Silva, Dunith Wellalage, Sheldon Cottrel, Barinder Sran, Karim Janat, Dushmanta Chameera, Matt Henry, Jamie Overton

**2024** (92):

Robin Minz, Gus Atkinson, Jhathavedh Subramanyan, Swastik Chhikara, Arshin Kulkarni, Mohd. Arshad Khan, Tanay Thyagarajann, Vishwanath Pratap Singh, Prince Choudhary, Saurav Chuahan, Avanish Rao Aravelly, Kaushal Tambe, Shashank Singh, Akash Vashisht, Mohit Ahlawat, Gourav Choudhary, Harvik Desai, Shakir Gandhi, Anmol Malhotra, Nikhil Naik, William Salzmann, Nihal Ullal, Basit Bashir, Waseem Bashir, Sachin Bhosale, Devendra Singh Bora, Gurnoor Singh Brar, Saurabh Dubey, Vishal Godara, Money Grewal, Arpit Guleria, Shamar Joseph, Mohammed Kaif, Shubham Kapse, Devang Karamta, Ravi Kumar, Raj Limbani, Kwena Maphaka, Lukman Hussain Meriwala, Venkatesh Muralidhara, William O'Rourke, Manish Reddy, Monish Reddy, Akhin Sathar, Divesh Sharma, Ashok Sharma, Rahul Shukla, Manit Singh, Gurjapneet Singh, Mustaq Beg, Shreyas Gurav, Vishu Kashyap, Bhuwan Rohilla, Digvesh Singh, B. Surya, Pankaj Yadav, Sahil Dhiwan, Raj Angad Bawa, Sarfaraz Khan, Kuldip Yadav, Rithik Easwaran, Ansh Gosai, Bhupen Lalwani, Tanmay Mishra, Subhranshu Senapati, Naushad Shaikh, Dhruv Shorey, P.A. Abdul, Murugan Abhishek, Jass Inder Baidwan, Raj Chaudhary, Ravi Chauhan, Vineet Dhankhar, Mohammad Kaif, Mohd Arslan Khan, Musheer Khan, Manvanth Kumar, Nasir Lone, Divij Mehra, Sanjay Pahal, Jitender Pal, Saumy Pandey, Ansh Patel, Pradosh Paul, Atal Rai, Suryansh Shedge, Ibrahim Zadran, Qais Ahamad, Fareed Ahmad, Dushmanta Chameera, Barinder Sran, Mohammad Waqar Salamkheil

**2025** (176):

Gurjapneet Singh, Vyshak Vijaykumar, Mohd. Arshad Khan, Gurnoor Singh Brar, Eshan Malinga, Vaibhav Suryavanshi, Shamar Joseph, Kamindu Mendis, Robin Minz, Vansh Bedi, Vipraj Nigam, Madhav Tiwari, Zeeshan Ansari, Yudhvir Charak, Prince Yadav, Yuvraj Chaudhary, Vignesh Puthur, Bevan John Jacobs, Venkata Satyanarayana Penmetsa, Raj Angad Bawa, Shrijith Krishnan, Pyla Avinash, Musheer Khan, Harnoor Pannu, Ashok Sharma, Suryansh  Shedge, Abhinandan Singh, Swastik Chhikara, Aniket Verma, Andre Siddarth, Ramakrishna Ghosh, Manvanth Kumar L, Digvesh Singh, Karteek Sharma, Tejasvi Singh, Siddharth Yadav, Saurabh Dubey, Aaqib Khan, Ankit Singh Rajpoot, Divesh Sharma, Kunal Singh Chibb, Deepak Devadiga, Ramesh Prasad, Shivam Shukla, Himanshu Singh, Tejpreet Singh, Musaif Ajaz, Akhil Rawat, Prateek Yadav, Abdul Bazith, Hardik Raj, M. Ajnas, Tejasvi Dahiya, Muhammed  Khan, Baltej Dhanda, Ravi Kumar, Vineet Panwar, Vidyadhar Patil, Kiran Chormale, Ashish Dahariya, Tushar Raheja, Sarthak Ranjan, Krish Bhagat, Sohraab Dhaliwal, Raj Limbani, Sayed Irfan Aftab, Anirudh Chowdhary, Anshuman Hooda, Prashant Sai Painkra, Yeddala Reddy, Atharva Kale, Abhishek Nair, Vishwanath Pratap Singh, Nasir Lone, S. Midhun, Maramreddy Reddy, Jonty Sidhu, Faridoon Dawoodzai, Praful Hinge, Vijay Kumar, Prayas Ray Barman, Jafar Jamal, Ayaz Khan, Rituraj Sharma, Kartik Chadha, Rajneesh Gurbani, Akash Vashisht, Anirudh  Kanwar, Shubham Kapse, Atif Mushtaq, Dipesh Parwani, Manish Reddy, Chetan Sharma, Avinash Singh, Mayank Gusain, Girinath Reddy, Yajas Sharma, Sanjay Yadav, Samarth Nagraj, Abhishek Saini, Dumindu Sewmina, Pradyuman Kumar Singh, Vasu Vats, Mohamed Ali, Uday Saharan, Ayush Vartak, Sumit Kumar Beniwal, Nishunk Birla, Digvijay Deshmukh, Lakshay Jain, Kritagya Singh, P. Vignesh, Sabhay Chadha, Hemanth Kumar, Rohan Rana, Ravi Yadav, Arjun Azad, Gaurav Gambhir, Shubham Garhwal, Tejasvi Jaiswal, Kamal Tripathi, Prashant Chauhan, Yash Dabas, Dhruv Kaushik, Akash Parkar, Vijay Yadav, Hardik Tamore, Vishal  Godara, Tripuresh  Singh, Sachin  Dhas, Ayush  Pandey, Upendra Singh Yadav, Avanish Aravelly, Harvik  Desai, Prince Choudhary, Prashant Solanki, Jhathavedh Subramanyan, Rishi Dhawan, L.R Chethan, Aryaman Singh Dhaliwal, Sanskar Rawat, Tanay Thyagarajann, Money Grewal, Shreyas Chavan, Roshan Waghsare, Bailapudi Yeswanth, Vicky Ostwal, Salil Arora, Ajitesh Guruswamy, Himanshu Chauhan, Arpit Guleria, Nishanth Saranu, Kuldip Yadav, Jass Inder Baidwan, Saumy Pandey, Ayush Mhatre, Emanjot Chahal, Mayank Rawat, S. Rithik Easwaran, Anmol Malhotra, Pradosh Paul, Shoun  Roger, Ajay Ahlawat, Leus Du Plooy, Zahir Khan Pakten, Jeffery Vandersay, Sediqullah Atal, Bhanuka Rajapaksa, Ibrahim Zadran, Sarfaraz Khan, Dushan Hemantha, Nangeyalia Kharote, Nahid Rana, Nathan Smith, Mayank Agarawal, Gus Atkinson

**2026** (154):

Sarfaraz Khan, Shivang Kumar, Prashant Veer, Kartik Sharma, Tejasvi Singh, Ashok Sharma, Yash Raj Punja, Prashant Solanki, Danish Malewar, Aman Rao Perala, Satvik Deswal, Vicky Ostwal, Salil Arora, Ravi Singh, Mohammad Izhar, Onkar Tarmale, Sahil Parakh, Amit Kumar, Vishal Nishad, Praful Hinge, Krains Fuletra, Vihaan Malhotra, Sarthak Ranjan, Brijesh Sharma, Kanishk Chouhan, Daksh Kamra, Jikku Bright, Yash Dicholkar, Rakibul Hasan, Naman Pushpak, Izaz Sawariya, Roshan Wagshare, R.S Ambrish, Macneil Noronha, R Rajkumar, Sunny Sandhu, Siddharth Yadav, R.Sonu Yadav, Waseem Khanday, Atif Mushtaq, Atal Rai, C.Rakshann Readdi, Manish Reddy, Nishanth Saranu, Deependra Singh, Rajat Verma, Rohit Yadav, Emanjot Chahal, Bal Krishna, Khilan Patel, Hardik Raj, Shreevatsha Acharya, Sadek Hussain, Shubham Kapse, Aaqib Khan, Sabir Khan, Bayanda Majola, Srihari Nair, Aman Shekhawat, Shreyan Chakraborty, Mayank Gusain, Akash Pugazhanthi, Shubham Rana, Maramreddy Reddy, Sagar Solanki, Aryaman Singh Dhaliwal, Vishal Mandwal, Arfaz Mohammad, Mridul Surroch, Anuj Thakral, Parth Vats, Nitin Sai Yadav, Krish Bhagat, Nasir Lone, Ishan Mulchandani, Akhil Scaria, Muhammed Sharafuddeen, K.Ajay Singh, Ritik Tada, Luckyrajsinh Vaghela, Mohamed Ali, Madhav Bajaj, Akshu Bajwa, Varun Raj Singh Bisht, Dian Forrester, Dhurmil Matkar, Parikshit Valsangkar, Chama Milind, Swastik Chikara, Rahul Raj Namala, Swastik Samal, Sooraj Sangaraju, Abhinav Tejrana, Edhen Tom, Ruchit Ahir, Vansh Bedi, Tushar Raheja, Raj Limbani, Yuvraj Chaudhary, Saurav Chuahan, Yashvardhan Dalal, Abhishek Pathak, Vijay Kumar, Vidyadhar Patil, PV.Satyanarayana Raju, Tejas Baroka, K.C. Cariappa, Kartik Chadha, Bailapudi Yeswanth, Kunal Chandela, Ayush Doseja, Qamran Iqbal, M.Dheeraj Kumar, Arsh Kabir Ranga, Adarsh Singh, Manvanth Kumar, Tanay Thyagarajann, Ajitesh Guruswamy, Siddharth Joon, Money Grewal, Arpit Guleria, Sunil Kumar, Divesh Sharma, Irfan Umair, Kuldip Yadav, Manan Bhardwaj, Shreyas Chavan, Parikshit Dhanak, Saumy Pandey, Jhathavedh Subramanyan, Sachin Dhas, Ahammed Imran, Ayaz Khan, Daniel Lategan, Siddhant Rana, Aaron Varghese, Abdul Bazith, Prince Rai, Ayush Vartak, Sanjay Yadav, Sayed Irfan Aftab, Esakkimuthu Ayyakutti, Ravi Kumar, Purav Agarwal, Arab Gul, Mayank Agarawal, Viyaskanth Vijayakanth, Bevon-John Jacobs, Muhammad Abbas, Nathan Smith, Md Shoriful Islam, Mohammad Waqar Salamkheil, Gus Atkinson, Jamie Smith
