$ErrorActionPreference = "Stop"
$BASE = "http://127.0.0.1:8000/api/v1"
$results = @()

function Log($msg) { Write-Host $msg }
function Pass($msg) { Write-Host "PASS: $msg" -ForegroundColor Green; $script:results += "PASS: $msg" }
function Fail($msg) { Write-Host "FAIL: $msg" -ForegroundColor Red; $script:results += "FAIL: $msg" }

# ─── TEST 1: Health check ───
Log "`n=== TEST 1: Health Check ==="
$rh = Invoke-WebRequest "$BASE/health" -UseBasicParsing -TimeoutSec 10
Log "Health status: $($rh.StatusCode)"

# ─── TEST 2: Login ───
Log "`n=== TEST 2: Login ==="
$loginBody = "username=doctor_test@rasacare.com&password=testpass"
$r3 = Invoke-WebRequest "$BASE/auth/login/access-token" -Method POST -Body $loginBody -ContentType "application/x-www-form-urlencoded" -UseBasicParsing
$tokenData = $r3.Content | ConvertFrom-Json
$token = $tokenData.access_token
Log "Login status: $($r3.StatusCode)"
Log "Token length: $($token.Length)"
Log "Role: $($tokenData.role)"
$authHeader = "Bearer " + $token
$headers = @{ "Authorization" = $authHeader }
Log "Auth header starts with: $($authHeader.Substring(0, 15))..."

# ─── TEST 3: Get patients ───
Log "`n=== TEST 3: Get Patients ==="
$r4 = Invoke-WebRequest "$BASE/patients" -Headers $headers -UseBasicParsing
$patientsJson = $r4.Content | ConvertFrom-Json
# Handle both array and single object
if ($patientsJson -is [array]) {
    $patients = $patientsJson
} else {
    $patients = @($patientsJson)
}
Log "Patients status: $($r4.StatusCode)"
Log "Patients count: $($patients.Count)"
# Find one with prakriti set
$testPatient = $null
foreach ($p in $patients) {
    if ($p.prakriti) { $testPatient = $p; break }
}
if (-not $testPatient) { $testPatient = $patients[0] }
$pid = $testPatient.id
Log "Using patient: $($testPatient.name) (ID: $pid, Prakriti: $($testPatient.prakriti))"

# ─── TEST 4: Add CKD Stage 3 medical history ───
Log "`n=== TEST 4: Add Medical History (CKD Stage 3) ==="
$medBody = @{
    condition_code = "CKD_3"
    condition_name = "CKD Stage 3"
    severity = "moderate"
    egfr = 42.0
    creatinine = 1.7
    diagnosed_on = "2024-01-15"
    notes = "Monitoring every 3 months"
    is_active = $true
} | ConvertTo-Json
try {
    $r5 = Invoke-WebRequest "$BASE/patients/$pid/medical-histories" -Method POST -Headers $headers -Body $medBody -ContentType "application/json" -UseBasicParsing
    $medResult = $r5.Content | ConvertFrom-Json
    $medId = $medResult.id
    Log "Medical history created: $($r5.StatusCode) ID: $medId"
    Log "Condition: $($medResult.condition_code) / $($medResult.condition_name)"
    Log "eGFR: $($medResult.egfr), Creatinine: $($medResult.creatinine)"
} catch {
    Log "ERROR creating medical history: $($_.Exception.Message)"
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $errBody = $reader.ReadToEnd()
        Log "Response body: $errBody"
    }
    $medId = $null
}

# ─── TEST 5: Add cholecystectomy surgical history ───
Log "`n=== TEST 5: Add Surgical History (Cholecystectomy) ==="
$surgBody = @{
    surgery_code = "CHOLECYSTECTOMY"
    surgery_name = "Gallbladder Removal"
    surgery_type = "major_abdominal"
    surgery_date = (Get-Date).AddMonths(-2).ToString("yyyy-MM-dd")
    months_post_op = 2
    current_status = "recovering"
    notes = "Laparoscopic, uncomplicated"
    is_active = $true
} | ConvertTo-Json
try {
    $r6 = Invoke-WebRequest "$BASE/patients/$pid/surgical-histories" -Method POST -Headers $headers -Body $surgBody -ContentType "application/json" -UseBasicParsing
    $surgResult = $r6.Content | ConvertFrom-Json
    $surgId = $surgResult.id
    Log "Surgical history created: $($r6.StatusCode) ID: $surgId"
    Log "Surgery: $($surgResult.surgery_code) / $($surgResult.surgery_name)"
    Log "Status: $($surgResult.current_status), Months post-op: $($surgResult.months_post_op)"
} catch {
    Log "ERROR creating surgical history: $($_.Exception.Message)"
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $errBody = $reader.ReadToEnd()
        Log "Response body: $errBody"
    }
    $surgId = $null
}

# ─── TEST 6: GET medical history list ───
Log "`n=== TEST 6: GET Medical Histories ==="
$r7 = Invoke-WebRequest "$BASE/patients/$pid/medical-histories" -Headers $headers -UseBasicParsing
$medList = $r7.Content | ConvertFrom-Json
if ($medList -isnot [array]) { $medList = @($medList) }
Log "Medical histories status: $($r7.StatusCode)"
Log "Count: $($medList.Count)"
foreach ($m in $medList) { Log "  - $($m.condition_code): $($m.severity)" }

# ─── TEST 7: GET surgical history list ───
Log "`n=== TEST 7: GET Surgical Histories ==="
$r8 = Invoke-WebRequest "$BASE/patients/$pid/surgical-histories" -Headers $headers -UseBasicParsing
$surgList = $r8.Content | ConvertFrom-Json
if ($surgList -isnot [array]) { $surgList = @($surgList) }
Log "Surgical histories status: $($r8.StatusCode)"
Log "Count: $($surgList.Count)"
foreach ($s in $surgList) { Log "  - $($s.surgery_code): $($s.current_status)" }

# ─── TEST 8: Generate diet plan (THE BIG ONE) ───
Log "`n=== TEST 8: Generate Diet Plan ==="
try {
    $r9 = Invoke-WebRequest "$BASE/diet/generate/$pid" -Method POST -Headers $headers -ContentType "application/json" -UseBasicParsing -TimeoutSec 120
    $diet = $r9.Content | ConvertFrom-Json
    Log "Diet generation status: $($r9.StatusCode)"
    Log "Patient: $($diet.patient_name), Prakriti: $($diet.prakriti)"
    
    $cp = $diet.clinical_profile
    Log "Clinical profile present: $($null -ne $cp)"
    
    if ($cp) {
        Log "Active conditions: $($cp.active_conditions -join ', ')"
        Log "Active surgeries: $($cp.active_surgeries -join ', ')"
        Log "Meal pattern: $($cp.meal_pattern)"
        Log "Calorie factor: $($cp.calorie_factor)"
        Log "Protein floor: $($cp.protein_floor_g)g"
        Log "Excluded foods: $($cp.excluded_food_count)"
        
        # Nutrient caps
        $caps = $cp.nutrient_caps
        if ($caps) {
            Log "Nutrient caps:"
            $caps.PSObject.Properties | ForEach-Object { Log "  $($_.Name): $($_.Value)" }
        }
        
        # Clinical warnings
        $warnings = $cp.clinical_warnings
        if ($warnings) {
            Log "Clinical warnings: $($warnings.Count)"
            foreach ($w in $warnings) { Log "  - [$($w.severity)] $($w.message)" }
        }
    }
    
    # Meals summary
    foreach ($mealKey in @("breakfast", "lunch", "dinner")) {
        $meal = $diet.meals.$mealKey
        if ($meal) {
            $items = $meal.items -join ", "
            Log "$($mealKey): $items"
        }
    }
} catch {
    Log "ERROR generating diet: $($_.Exception.Message)"
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $errBody = $reader.ReadToEnd()
        Log "Response body: $errBody"
    }
    $cp = $null
}

# ─── ASSERTIONS ───
Log "`n=== ASSERTIONS ==="

# A1: CKD_3 in active conditions
if ($cp -and ($cp.active_conditions -contains "CKD_3")) {
    Pass "CKD_3 in active conditions"
} else {
    Fail "CKD_3 not in active conditions (got: $($cp.active_conditions -join ', '))"
}

# A2: Protein cap set (CKD = low protein)
if ($cp -and $cp.nutrient_caps -and $cp.nutrient_caps.protein_g) {
    $protCap = $cp.nutrient_caps.protein_g
    if ($protCap -le 60) {
        Pass "Protein cap set ($($protCap)g)"
    } else {
        Fail "Protein cap too high ($($protCap)g, expected <= 60)"
    }
} else {
    Fail "No protein cap in nutrient_caps"
}

# A3: Cholecystectomy surgery in active surgeries
if ($cp -and ($cp.active_surgeries -contains "CHOLECYSTECTOMY")) {
    Pass "CHOLECYSTECTOMY in active surgeries"
} else {
    Fail "CHOLECYSTECTOMY not in active surgeries (got: $($cp.active_surgeries -join ', '))"
}

# A4: Fat cap set (cholecystectomy = low fat)
if ($cp -and $cp.nutrient_caps -and $cp.nutrient_caps.fat_g) {
    $fatCap = $cp.nutrient_caps.fat_g
    if ($fatCap -le 40) {
        Pass "Fat cap set ($($fatCap)g) - cholecystectomy active"
    } else {
        Fail "Fat cap too high ($($fatCap)g, expected <= 40)"
    }
} else {
    Fail "No fat cap in nutrient_caps"
}

# A5: Clinical warnings present
if ($cp -and $cp.clinical_warnings -and $cp.clinical_warnings.Count -gt 0) {
    Pass "$($cp.clinical_warnings.Count) clinical warnings present"
} else {
    Fail "No clinical warnings in response"
}

# ─── TEST 9: Update medical history (lab improvement) ───
Log "`n=== TEST 9: Update Medical History ==="
if ($medId) {
    $updateBody = @{ egfr = 51.0; severity = "controlled" } | ConvertTo-Json
    try {
        $r10 = Invoke-WebRequest "$BASE/patients/$pid/medical-histories/$medId" -Method PUT -Headers $headers -Body $updateBody -ContentType "application/json" -UseBasicParsing
        $updated = $r10.Content | ConvertFrom-Json
        Log "Updated: $($r10.StatusCode) - eGFR now: $($updated.egfr), severity: $($updated.severity)"
    } catch {
        Log "ERROR updating: $($_.Exception.Message)"
    }
} else {
    Log "SKIP: no medId to update"
}

# ─── TEST 10: Delete medical history ───
Log "`n=== TEST 10: Delete Medical History ==="
if ($medId) {
    try {
        $r11 = Invoke-WebRequest "$BASE/patients/$pid/medical-histories/$medId" -Method DELETE -Headers $headers -UseBasicParsing
        Log "Delete status: $($r11.StatusCode)"
    } catch {
        # 204 No Content throws in PowerShell sometimes
        if ($_.Exception.Response.StatusCode.value__ -eq 204) {
            Log "Delete status: 204 (No Content)"
        } else {
            Log "ERROR deleting: $($_.Exception.Message)"
        }
    }
} else {
    Log "SKIP: no medId to delete"
}

# ─── TEST 11: Delete surgical history ───
Log "`n=== TEST 11: Delete Surgical History ==="
if ($surgId) {
    try {
        $r12 = Invoke-WebRequest "$BASE/patients/$pid/surgical-histories/$surgId" -Method DELETE -Headers $headers -UseBasicParsing
        Log "Delete status: $($r12.StatusCode)"
    } catch {
        if ($_.Exception.Response.StatusCode.value__ -eq 204) {
            Log "Delete status: 204 (No Content)"
        } else {
            Log "ERROR deleting: $($_.Exception.Message)"
        }
    }
} else {
    Log "SKIP: no surgId to delete"
}

# ─── Summary ───
Log "`n=== ALL TESTS COMPLETE ==="
Log "Results:"
$results | ForEach-Object { Log "  $_" }
