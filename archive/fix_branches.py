with open('sim_engine.py','r') as f:
    lines = f.readlines()

for i in range(len(lines)):
    if 'cap_positions = [' in lines[i] and '0.047' in lines[i] and i > 500 and i < 610:
        print(f'Found at line {i+1}')
        
        # Replace this line
        lines[i] = '    # 33 ARTERIOLES ONLY (trunk r>1mm filtered out)\n'
        
        # Insert new lines after
        new_lines = [
            '    # Tumor arterioles: 32(s=47), 17,27,36(s=51.7), 30(s=55.7)\n',
            '    PARENT_R = 1.25e-3\n',
            '    cap_positions = [0.047, 0.0517, 0.0517, 0.0517, 0.0557, 0.0661, 0.0661, 0.0661, 0.0797, 0.0797, 0.0797, 0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158, 0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496, 0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793, 0.192, 0.192, 0.192]\n',
        ]
        for k, nl in enumerate(new_lines):
            lines.insert(i+1+k, nl)
        
        # Find cap_radii and cap_is_tumor in next 15 lines
        for j in range(i+4, min(i+20, len(lines))):
            if 'cap_radii' in lines[j] and '=' in lines[j]:
                lines[j] = '    cap_radii = [0.39e-3, 0.29e-3, 0.44e-3, 0.44e-3, 0.49e-3, 0.58e-3, 0.87e-3, 0.87e-3, 0.26e-3, 0.20e-3, 0.26e-3, 0.28e-3, 0.43e-3, 0.43e-3, 0.22e-3, 0.35e-3, 0.22e-3, 0.35e-3, 0.83e-3, 0.83e-3, 0.43e-3, 0.61e-3, 0.61e-3, 0.31e-3, 0.29e-3, 0.47e-3, 0.47e-3, 0.30e-3, 0.34e-3, 0.34e-3, 0.87e-3, 0.87e-3, 0.48e-3]\n'
                print(f'Fixed cap_radii at line {j+1}')
                break
        
        for j in range(i+4, min(i+22, len(lines))):
            if 'cap_is_tumor' in lines[j] and '=' in lines[j]:
                lines[j] = '    cap_is_tumor = [True, True, True, True, True, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False]\n'
                print(f'Fixed cap_is_tumor at line {j+1}')
                break
        
        for j in range(i+4, min(i+25, len(lines))):
            if 'Capillaries:' in lines[j] or '44' in lines[j]:
                lines[j] = '    print(f"  Branches: {len(cap_positions)} arterioles, 5 tumor-feeding")\n'
                print(f'Fixed print at line {j+1}')
                break
        break

with open('sim_engine.py','w') as f:
    f.writelines(lines)
print('Done - 33 arterioles')
