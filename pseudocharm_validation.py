import math
import sys

# --- IMPORTS ---
# Ensure pseudo_charm_lib.py and validation_dataset.py are in the same folder
try:
    from pseudo_charm_lib import PseudoCharm
    from pseudocharm_validation_dataset import validation_dataset
except ImportError as e:
    print(f"CRITICAL ERROR: {e}")
    print("Please ensure 'pseudo_charm_lib.py' and 'validation_dataset.py' are in the current directory.")
    sys.exit(1)

def run_validation():
    print("="*60)
    print("ASTRO-CHARM FULL VALIDATION SUITE")
    print("="*60)

    # 1. Split Dataset based on 'model_used' flag or presence of hscrp
    # Note: We assume the validation_dataset list contains dictionaries with 'official_risk' and input keys.
    
    data_with_crp = []
    data_no_crp = []

    for d in validation_dataset:
        # Determine model intent
        model_flag = d.get('model_used')
        hscrp_val = d.get('hscrp')
        
        # Logic: If explicitly flagged 'with_crp' OR (no flag and has valid CRP), use CRP model
        has_valid_crp = hscrp_val is not None and str(hscrp_val).strip() != ''
        
        if model_flag == 'with_crp':
            data_with_crp.append(d)
        elif model_flag == 'no_crp':
            data_no_crp.append(d)
        else:
            # Auto-detect if flag is missing
            if has_valid_crp:
                data_with_crp.append(d)
            else:
                data_no_crp.append(d)

    print(f"Total Cases Loaded: {len(validation_dataset)}")
    print(f"  - Cohort 1 (With hs-CRP): {len(data_with_crp)} cases")
    print(f"  - Cohort 2 (No hs-CRP):   {len(data_no_crp)} cases")

    # 2. Validation Function
    def validate_cohort(name, dataset):
        print(f"\n" + "-"*60)
        print(f"VALIDATING: {name}")
        print("-"*60)
        
        if not dataset:
            print("No data found for this cohort.")
            return

        sse = 0
        max_raw_diff = 0
        exact_matches = 0
        mismatches = []

        for i, case in enumerate(dataset):
            official = float(case['official_risk'])
            
            # A. Get Rounded Output (for Exact Match check)
            calc_rounded = PseudoCharm.calculate_risk(case, round_output=True)
            
            # B. Get Raw Output (for MSE/Precision check)
            calc_raw = PseudoCharm.calculate_risk(case, round_output=False)
            
            # Check Match
            # We allow a tiny epsilon for float comparison, though rounded should be exact
            if abs(calc_rounded - official) < 0.001:
                exact_matches += 1
            else:
                mismatches.append({
                    'index': i,
                    'official': official,
                    'calc_rounded': calc_rounded,
                    'calc_raw': calc_raw,
                    'data': case
                })

            # Stats
            diff = abs(calc_raw - official)
            sse += diff ** 2
            if diff > max_raw_diff:
                max_raw_diff = diff

        # Report
        mse = sse / len(dataset)
        accuracy = (exact_matches / len(dataset)) * 100.0
        
        print(f"Results for {len(dataset)} cases:")
        print(f"  > Exact Matches (1 decimal): {exact_matches} ({accuracy:.1f}%)")
        print(f"  > Mean Squared Error (Raw):  {mse:.8f}")
        print(f"  > Max Error (Raw):           {max_raw_diff:.6f}%")
        
        if mismatches:
            print(f"\n  ! WARNING: {len(mismatches)} Mismatches Found:")
            # Sort by magnitude of error
            mismatches.sort(key=lambda x: abs(x['official'] - x['calc_rounded']), reverse=True)
            
            for m in mismatches[:10]: # Show top 10
                d = m['data']
                print(f"    Case {m['index']}: Official {m['official']}% vs Calc {m['calc_rounded']}% (Raw: {m['calc_raw']:.4f})")
                print(f"      Inputs: Age={d['age']} Sex={d['gender']} Race={d.get('race_code')} CAC={d['cac']} CRP={d.get('hscrp')}")

    # 3. Execute
    validate_cohort("Model 1: With hs-CRP", data_with_crp)
    validate_cohort("Model 2: No hs-CRP", data_no_crp)
    
    print("\n" + "="*60)
    print("End of Validation")

if __name__ == "__main__":
    run_validation()
