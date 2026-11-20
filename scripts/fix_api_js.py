with open('frontend/src/services/api.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for l in lines:
    if 'getFieldInSARDeformation:' in l:
        new_lines.append("  getFieldInSARDeformation: (fieldId) => request(`/satellite/fields/${fieldId}/insar-deformation`, { method: 'GET' }),\n")
    elif 'getFieldDroughtProducts:' in l:
        new_lines.append("  getFieldDroughtProducts: (fieldId) => request(`/satellite/fields/${fieldId}/drought-observation-products`, { method: 'GET' }),\n")
    else:
        new_lines.append(l)

with open('frontend/src/services/api.js', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("api.js fixed successfully!")
