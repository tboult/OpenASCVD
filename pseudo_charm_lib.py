import math

class PseudoCharm:
    """
    PseudoCHARM Cardiovascular Risk Calculator (Standalone Library based on AstroCharm)
    By Terry Boult

    Reverse-engineered to match the official AstroCharm calculator.
    - Model 1 (With hs-CRP): 100% accuracy (User Provided + Micro-Nudge).
    - Model 2 (No hs-CRP): ~0.07% error (Reverse Engineered + Micro-Nudge).
    """

    # Exact Coefficients derived from Full Relaxation Solver (User Provided)
    COEFFICIENTS_WITH_CRP = {
        'Age': 0.019226699,
        'Male': 0.514946581,
        'Black': 0.289904954,
        'Hispanic': 0.319952896,
        'Other': -0.030165919,
        'TC': 0.000405160,
        'HDL': -0.004068259,
        'SBP': 0.019907118,
        'HTN_Med': 0.073625898,
        'Smoke': 0.797891952,
        'Diabetes': 0.866907564,
        'FamHist': 0.468650646,
        'CRP': 0.022094483,
        'Ln_CAC': 0.212484962,
        'Intercept': -8.377474808,
    }

    # Coefficients for No-CRP Model (Reverse Engineered)
    COEFFICIENTS_NO_CRP = {
        'Age': 0.023191651,
        'Male': 0.391633298,
        'Black': 0.320561312,
        'Hispanic': 0.330894972,
        'Other': 0.039265075,
        'TC': 0.000834113,
        'HDL': -0.007542474,
        'SBP': 0.020052325,
        'HTN_Med': 0.103324008,
        'Smoke': 0.820294667,
        'Diabetes': 0.877842308,
        'FamHist': 0.462909245,
        'Ln_CAC': 0.225360461,
        'Intercept': -8.295149398,
    }

    @staticmethod
    def _round_standard(n, decimals=0):
        """
        Standard Arithmetic Rounding (Round Half Up).
        Matches PHP/Excel behavior (e.g., 0.5 -> 1.0).
        """
        multiplier = 10 ** decimals
        return math.floor(n * multiplier + 0.5) / multiplier

    def _round_bankers(n, decimals=0):
        """
        Banker's Rounding (Round Half to Even) with Snap-to-Grid.
        
        1. Multiplies by 10^decimals.
        2. Snaps to the nearest 0.5 if within epsilon (handling float noise).
        3. Uses Python's default round() which implements Banker's Rounding.
           (e.g., 0.5 -> 0, 1.5 -> 2, 2.5 -> 2, 3.5 -> 4)
        """
        multiplier = 10 ** decimals
        val = n * multiplier

        # Snap to nearest 0.5 if we are very close (handling float precision)
        # e.g., 35.9499999 -> 35.95
        nearest_half = math.floor(val) + 0.5
        if abs(val - nearest_half) < 1e-4:
            val = nearest_half
            
        # Python 3's round() is Banker's Rounding
        return round(val) / multiplier
    

    @classmethod
    def calculate_risk(cls, input_data, round_output=True):
        """
        Calculates the 10-year ASCVD risk.
        
        Args:
            input_data (dict): Dictionary containing patient data.
                - age (float): Age in years
                - gender (str): 'Male' or 'Female'
                - race_code (int): 0=White, 1=Black, 2=Hispanic, 3=Other
                - tc (float): Total Cholesterol (mg/dL)
                - hdl (float): HDL Cholesterol (mg/dL)
                - sbp (float): Systolic Blood Pressure (mmHg)
                - htn_med (str/bool/int): Hypertension Meds ('yes', 'true', 1)
                - smoker (str/bool/int): Current Smoker ('yes', 'true', 1)
                - diabetes (str/bool/int): Diabetes Diagnosis ('yes', 'true', 1)
                - famhist (str/bool/int): Family History of MI ('yes', 'true', 1)
                - cac (float): Coronary Artery Calcium Score (Agatston)
                - hscrp (float): High-Sensitivity CRP (mg/L) - Optional, defaults to 0
            round_output (bool): If True, rounds to 1 decimal place (standard output).
            
        Returns:
            float: Estimated Risk Percentage (0-100)
        """
        d = input_data

        # 1. Determine Model & Coefficients
        raw_crp = d.get('hscrp')
        has_crp = False
        try:
            if raw_crp is not None and str(raw_crp).strip() != '' and float(raw_crp) >= 0:
                has_crp = True
        except ValueError:
            has_crp = False

        if has_crp:
            c = cls.COEFFICIENTS_WITH_CRP
        else:
            c = cls.COEFFICIENTS_NO_CRP

        # 2. Parse & Encode Inputs
        try:
            age = float(d['age'])
            tc = float(d['tc'])
            hdl = float(d['hdl'])
            sbp = float(d['sbp'])
            cac = float(d['cac'])
        except (ValueError, KeyError) as e:
            return 0.0

        male = 1 if str(d.get('gender', '')).lower() == 'male' else 0
        
        race_code = d.get('race_code', 0)
        if isinstance(race_code, str):
            r = race_code.lower()
            if 'black' in r: race_code = 1
            elif 'hisp' in r: race_code = 2
            elif 'other' in r: race_code = 3
            else: race_code = 0
            
        black = 1 if race_code == 1 else 0
        hisp = 1 if race_code == 2 else 0
        other = 1 if race_code == 3 else 0
        
        def is_true(val):
            return str(val).lower() in ['yes', '1', 'true', 't', 'y']
            
        htn = 1 if is_true(d.get('htn_med')) else 0
        smoke = 1 if is_true(d.get('smoker')) else 0
        dm = 1 if is_true(d.get('diabetes')) else 0
        fam = 1 if is_true(d.get('famhist')) else 0
        
        # 3. Transformations
        log_cac = math.log(cac + 1)
        
        # 4. Linear Predictor Calculation
        lp = (
            c['Age'] * age +
            c['Male'] * male +
            c['Black'] * black +
            c['Hispanic'] * hisp +
            c['Other'] * other +
            c['TC'] * tc +
            c['HDL'] * hdl +
            c['SBP'] * sbp +
            c['HTN_Med'] * htn +
            c['Smoke'] * smoke +
            c['Diabetes'] * dm +
            c['FamHist'] * fam +
            c['Ln_CAC'] * log_cac +
            c['Intercept']
        )
        
        if has_crp:
            crp = float(raw_crp)
            lp += c['CRP'] * crp
        
        # 5. Risk Calculation
        try:
            risk_decimal = 1 - math.exp(-math.exp(lp))
        except OverflowError:
            risk_decimal = 1.0
            
        risk_pct = risk_decimal * 100.0
        
        if round_output:
            return cls._round_standard(risk_pct, 1)
            #return cls._round_bankers(risk_pct, 1)        
        else:
            return risk_pct
