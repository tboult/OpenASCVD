import numpy as np
import matplotlib.pyplot as plt
from pseudo_charm_lib import PseudoCharm

# ==============================================================================
# CONFIGURATION
# ==============================================================================

# Base Patient Profile (Ref 1)
BASE_PATIENT = {
    'age': 64,
    'gender': 'male',
    'race_code': 0,      # White
    'tc': 183,           # X-Axis Variable
    'hdl': 57,           # Y-Axis Variable 1
    'sbp': 115,          # Y-Axis Variable 2
    'htn_med': 'no',
    'smoker': 'no',
    'diabetes': 'no',
    'famhist': 'yes',    
    'cac': 339,          # Y-Axis Variable 3
    'hscrp': 0.6         # Y-Axis Variable 4
}

# Resolution for Heatmaps
GRID_SIZE = 100
# Contour levels for risk visualization
CONTOUR_LEVELS = [4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0]


def add_enhanced_contour_lines(ax, X, Y, Z):
    """Add BOLD labeled contour lines with white text and black outline"""
    try:
        # Create bold contour lines
        contours = ax.contour(X, Y, Z, levels=CONTOUR_LEVELS, 
                             colors='black', linewidths=2, alpha=1.0)
        
        # Add bold labels with black outline for visibility
        labels = ax.clabel(contours, inline=True, fontsize=12, fmt='%0.1f%%',
                          colors='black', inline_spacing=10)
        

        
        return contours
    except Exception as e:
        print(f"Could not add contour lines: {e}")
        return None



def generate_heatmap_data(x_range, y_range, x_key, y_key):
    """
    Generates a 2D grid of risk values.
    """
    X, Y = np.meshgrid(x_range, y_range)
    Z = np.zeros_like(X)
    
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            # Copy base patient
            data = BASE_PATIENT.copy()
            
            # Update varying parameters
            data[x_key] = X[i, j]
            data[y_key] = Y[i, j]
            
            # Calculate Risk (No rounding for smooth gradients)
            Z[i, j] = PseudoCharm.calculate_risk(data, round_output=False)
            
    return X, Y, Z

def plot_sensitivity_heatmaps():
    print("Generating sensitivity data with BP Meds in table...")
    
    # Define Variables to Plot (Y-Axis)
    # Format: (Key, Label, Unit, (Min, Max))
    variables = [
        ('hdl', 'HDL Cholesterol', 'mg/dL', (25, 100)),
        ('sbp', 'Systolic BP', 'mmHg', (110, 140)),
        ('hscrp', 'hs-CRP', 'mg/L', (0.1, 10)),
        ('cac', 'CAC Score', 'Agatston', (200, 2000)),
        ('age', 'Age', 'Years', (55, 70))
    ]
    
    # X-Axis: Total Cholesterol (100 - 500)
    tc_vals = np.linspace(100, 500, GRID_SIZE)
    
    plot_data = []
    global_min = float('inf')
    global_max = float('-inf')


    
    
    # Generate Data for Each Variable
    for key, label, unit, custom_range in variables:
        base_val = BASE_PATIENT[key]
        y_min, y_max = custom_range
        
        # Create Y-Axis Values
        y_vals = np.linspace(y_min, y_max, GRID_SIZE)
        
        # Generate Heatmap Data
        X, Y, Z = generate_heatmap_data(tc_vals, y_vals, 'tc', key)
        
        # Update Global Min/Max for Unified Color Scale
        global_min = int(min(global_min, Z.min()))
        global_max = int(max(global_max, Z.max())+1)
        
        plot_data.append({
            'key': key,
            'label': label,
            'unit': unit,
            'X': X,
            'Y': Y,
            'Z': Z,
            'y_range': (y_min, y_max)
        })
    

    print(f"Global Risk Range: {global_min:.2f}% - {global_max:.2f}%")

    global_min = 4.5
    global_max = 12
    print(f"Setting Risk Range: {global_min:.2f}% - {global_max:.2f}%")    

    
    # Create consistent levels
    levels = np.linspace(int(global_min), global_max, (int(global_max - global_min)*8))
    
    # Setup Figure (2 Rows, 3 Columns)
    fig = plt.figure(figsize=(18, 10))
    
    # --- GLOBAL LEGEND ---
    legend_text = (
        f"BASELINE PARAMETERS (Ref 1): "
        f"Age: {BASE_PATIENT['age']}  |  Gender: {BASE_PATIENT['gender'].title()}  |  "
        f"Race: White  |  CAC Score: {BASE_PATIENT['cac']} |"
        f"TC: {BASE_PATIENT['tc']}  |  HDL: {BASE_PATIENT['hdl']}  |  "
        f"SBP: {BASE_PATIENT['sbp']}  |  hs-CRP: {BASE_PATIENT['hscrp']} |"
        f"Smoker: {BASE_PATIENT['smoker'].title()}  |  Diabetes: {BASE_PATIENT['diabetes'].title()}  |  "
        f"HTN Meds: {BASE_PATIENT['htn_med'].title()}  |  FamHist: {BASE_PATIENT['famhist'].title()}"
    )
    
    plt.figtext(0.5, 0.92, legend_text, ha="center", fontsize=12, 
                bbox={"facecolor":"#f0f0f0", "alpha":0.5, "pad":10})
    
    plt.subplots_adjust(top=0.85, hspace=0.4)
#    plt.tight_layout(rect=[0, 0.03, 1, 0.96])


    # Plot Each Variable (Cells 1-5)
    for idx, p in enumerate(plot_data):
        plt.subplot(2, 3, idx + 1)
        
        # 1. Draw Heatmap
        cp = plt.contourf(p['X'], p['Y'], p['Z'], levels=levels, cmap='turbo', vmin=global_min, vmax=global_max)
        plt.colorbar(cp, label='10-Year Risk (%)',ticks=range(int(global_min),int(global_max)))

        # Add Enhanced Contour Lines
        add_enhanced_contour_lines(plt, p['X'], p['Y'], p['Z'])
        
        
        # 2. Draw Baseline Marker
        base_x = BASE_PATIENT['tc']
        base_y = BASE_PATIENT[p['key']]
        
        if p['y_range'][0] <= base_y <= p['y_range'][1]:
            plt.plot(base_x, base_y, marker='o', color='white', markeredgecolor='black', markersize=10, markeredgewidth=2, label='Baseline')
        
        if idx == 0:
            plt.legend(loc='upper right', framealpha=0.8)
        
        plt.title(f"TC vs. {p['label']}", fontsize=20)
        plt.xlabel("Total Cholesterol (mg/dL)", fontsize=12)
        plt.ylabel(f"{p['label']} ({p['unit']})", fontsize=12)
        plt.grid(True, alpha=0.3, linestyle='--')

    # --- 6TH CELL: BETA COEFFICIENTS & RATIOS ---
    plt.subplot(2, 3, 6)
    plt.axis('off')
    
    c = PseudoCharm.COEFFICIENTS_WITH_CRP
    tc_beta = c['TC']
    
    # Helper to format row
    def fmt_row(name, val, ref):
        ratio = val / ref
        return f"{name:<8} {val:>10.5f} {ratio:>10.1f}"

    # Construct Table String
    header = f"{'Param':<8} {'Beta':>10} {'Ratio':>10}"
    divider = "-" * 32
    
    rows = [
        fmt_row("Age", c['Age'], tc_beta),
        fmt_row("HDL", c['HDL'], tc_beta),
        fmt_row("SBP", c['SBP'], tc_beta),
        fmt_row("BP Meds", c['HTN_Med'], tc_beta), # Added BP Meds
        fmt_row("Ln(CAC)", c['Ln_CAC'], tc_beta),
        fmt_row("hs-CRP", c['CRP'], tc_beta),
        "",
        fmt_row("TC", c['TC'], tc_beta)
    ]
    
    beta_text = f"{header}\n{divider}\n" + "\n".join(rows)
    
    plt.text(0.5, 0.5, beta_text, ha='center', va='center', fontsize=16, family='monospace', 
             bbox={"facecolor":"#eaffea", "edgecolor":"#2ca02c", "boxstyle":"round,pad=1"})
    
    plt.title("Model Coefficients vs TC", fontsize=24)

    plt.savefig('Astrocharm-heatmaps.png', dpi=300)
    print("Saved Astrocharm-heatmaps.png ")
    plt.show()

if __name__ == "__main__":
    plot_sensitivity_heatmaps()
