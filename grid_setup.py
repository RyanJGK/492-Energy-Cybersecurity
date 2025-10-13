import pandapower as pp
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def create_basic_grid():
    """Create a basic pandapower grid with generators, loads, and lines."""
    
    # Initialize a network
    net = pp.create_empty_network()
    
    # Create buses (nodes)
    bus1 = pp.create_bus(net, vn_kv=110, name="Slack Bus")
    bus2 = pp.create_bus(net, vn_kv=110, name="Generator Bus")
    bus3 = pp.create_bus(net, vn_kv=110, name="Load Bus 1")
    bus4 = pp.create_bus(net, vn_kv=22, name="Load Bus 2")
    
    # Create lines connecting buses (using parameters instead of std_type)
    pp.create_line_from_parameters(net, bus1, bus2, length_km=10, r_ohm_per_km=0.05, 
                                   x_ohm_per_km=0.1, c_nf_per_km=100, max_i_ka=0.5, name="Line 1-2")
    pp.create_line_from_parameters(net, bus2, bus3, length_km=15, r_ohm_per_km=0.05, 
                                   x_ohm_per_km=0.1, c_nf_per_km=100, max_i_ka=0.5, name="Line 2-3")
    pp.create_line_from_parameters(net, bus3, bus4, length_km=5, r_ohm_per_km=0.1, 
                                   x_ohm_per_km=0.2, c_nf_per_km=80, max_i_ka=0.3, name="Line 3-4")
    
    # Create transformer (110kV to 22kV)
    pp.create_transformer_from_parameters(net, bus3, bus4, sn_mva=40, vn_hv_kv=110, vn_lv_kv=22, 
                                          pfe_kw=25, i0_percent=0.8, vkr_percent=0.25, vk_percent=6, name="Trafo 3-4")
    
    # Create external grid (slack bus)
    pp.create_ext_grid(net, bus1, vm_pu=1.0, name="External Grid")
    
    # Create generators
    pp.create_gen(net, bus2, p_mw=50, vm_pu=1.02, name="Wind Farm")
    
    # Create loads
    pp.create_load(net, bus3, p_mw=30, q_mvar=10, name="Industrial Load 1")
    pp.create_load(net, bus4, p_mw=20, q_mvar=8, name="Residential Load 2")
    
    # Create shunt (capacitor bank for reactive power)
    pp.create_shunt(net, bus4, q_mvar=5, name="Capacitor Bank")
    
    return net


def analyze_grid(net):
    """Run power flow analysis on the grid."""
    
    print("=" * 60)
    print("PANDAPOWER GRID ANALYSIS")
    print("=" * 60)
    
    # Run power flow
    try:
        pp.runpp(net)
        print("\n✓ Power flow converged successfully")
    except Exception as e:
        print(f"\n✗ Power flow failed: {e}")
        return
    
    # Bus analysis
    print("\n--- BUS DATA ---")
    print(net.bus[["name", "vn_kv"]].to_string())
    print("\nBus Voltage Results (pu):")
    print(net.res_bus[["vm_pu", "va_degree", "p_mw", "q_mvar"]].to_string())
    
    # Generator analysis
    if len(net.gen) > 0:
        print("\n--- GENERATOR DATA ---")
        print(net.gen[["name", "p_mw", "vm_pu"]].to_string())
        print("\nGenerator Results:")
        print(net.res_gen[["p_mw", "q_mvar", "va_degree"]].to_string())
    
    # Load analysis
    if len(net.load) > 0:
        print("\n--- LOAD DATA ---")
        print(net.load[["name", "p_mw", "q_mvar"]].to_string())
        print("\nLoad Results:")
        print(net.res_load[["p_mw", "q_mvar"]].to_string())
    
    # Line analysis
    if len(net.line) > 0:
        print("\n--- LINE DATA ---")
        print(net.line[["name", "length_km", "from_bus", "to_bus"]].to_string())
        print("\nLine Loading (%):")
        print((net.res_line["loading_percent"]).to_string())
        # Check available columns for losses
        if "p_from_mw" in net.res_line.columns and "p_to_mw" in net.res_line.columns:
            losses_mw = (net.res_line["p_from_mw"] + net.res_line["p_to_mw"]).abs()
            print("\nLine Losses (MW):")
            print(losses_mw.to_string())
            total_loss_mw = losses_mw.sum()
            print(f"\nTotal Network Loss: {total_loss_mw:.2f} MW")
        else:
            print("\nLine power flow data available columns:", net.res_line.columns.tolist())
    
    # Transformer analysis
    if len(net.trafo) > 0:
        print("\n--- TRANSFORMER DATA ---")
        print(net.trafo[["name", "sn_mva", "vn_hv_kv", "vn_lv_kv"]].to_string())
        print("\nTransformer Results:")
        print(net.res_trafo[["p_hv_mw", "q_hv_mvar", "p_lv_mw", "q_lv_mvar", "loading_percent"]].to_string())


def visualize_grid(net):
    """Plot the network results."""
    
    try:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Plot 1: Voltage profile
        ax1 = axes[0]
        bus_indices = net.bus.index
        bus_names = net.bus.loc[bus_indices, "name"].tolist()
        voltages = net.res_bus.loc[bus_indices, "vm_pu"]
        colors = ['green' if 0.95 <= v <= 1.05 else 'orange' if 0.9 <= v <= 1.1 else 'red' 
                  for v in voltages]
        ax1.bar(range(len(voltages)), voltages, color=colors)
        ax1.axhline(y=1.0, color='k', linestyle='--', alpha=0.3, label='Nominal (1.0 pu)')
        ax1.axhline(y=0.95, color='orange', linestyle='--', alpha=0.3, label='Lower Limit (0.95 pu)')
        ax1.axhline(y=1.05, color='orange', linestyle='--', alpha=0.3, label='Upper Limit (1.05 pu)')
        ax1.set_xticks(range(len(bus_names)))
        ax1.set_xticklabels(bus_names, rotation=45, ha='right')
        ax1.set_ylabel("Voltage (pu)")
        ax1.set_title("Bus Voltage Profile")
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Line loading
        ax2 = axes[1]
        if len(net.line) > 0:
            line_names = net.line["name"].tolist()
            loading = net.res_line["loading_percent"].tolist()
            colors_line = ['green' if l <= 80 else 'orange' if l <= 100 else 'red' for l in loading]
            ax2.bar(range(len(loading)), loading, color=colors_line)
            ax2.axhline(y=80, color='orange', linestyle='--', alpha=0.5, label='Warning (80%)')
            ax2.axhline(y=100, color='red', linestyle='--', alpha=0.5, label='Max (100%)')
            ax2.set_xticks(range(len(line_names)))
            ax2.set_xticklabels(line_names, rotation=45, ha='right')
            ax2.set_ylabel("Loading (%)")
            ax2.set_title("Line Loading")
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig("pandapower_grid.png", dpi=150, bbox_inches='tight')
        print("\n✓ Grid visualization saved as 'pandapower_grid.png'")
        plt.show()
        
    except Exception as e:
        print(f"\n✗ Visualization failed: {e}")


def export_grid_data(net):
    """Export grid data to CSV for later use."""
    
    net.bus.to_csv("buses.csv")
    net.line.to_csv("lines.csv")
    net.gen.to_csv("generators.csv")
    net.load.to_csv("loads.csv")
    net.res_bus.to_csv("bus_results.csv")
    
    if len(net.line) > 0:
        net.res_line.to_csv("line_results.csv")
    if len(net.gen) > 0:
        net.res_gen.to_csv("gen_results.csv")
    
    print("\n✓ Grid data exported to CSV files")
    print("  - buses.csv")
    print("  - lines.csv")
    print("  - generators.csv")
    print("  - loads.csv")
    print("  - bus_results.csv")
    if len(net.line) > 0:
        print("  - line_results.csv")
    if len(net.gen) > 0:
        print("  - gen_results.csv")


def print_network_summary(net):
    """Print a summary of the network."""
    
    print("\n" + "=" * 60)
    print("NETWORK SUMMARY")
    print("=" * 60)
    print(f"Buses: {len(net.bus)}")
    print(f"Lines: {len(net.line)}")
    print(f"Transformers: {len(net.trafo)}")
    print(f"Generators: {len(net.gen)}")
    print(f"Loads: {len(net.load)}")
    print(f"Shunts: {len(net.shunt)}")


if __name__ == "__main__":
    # Create grid
    print("Creating basic pandapower grid...")
    net = create_basic_grid()
    print_network_summary(net)
    
    # Analyze
    analyze_grid(net)
    
    # Visualize
    print("\nGenerating visualization...")
    visualize_grid(net)
    
    # Export
    export_grid_data(net)
    
    print("\n" + "=" * 60)
    print("Setup complete! Grid is ready for the next steps.")
    print("=" * 60)