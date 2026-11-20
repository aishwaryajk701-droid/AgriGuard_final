import os
import shutil
import glob

def clean_project():
    reclaimed_bytes = 0
    removed_items = []

    # 1. 15 massive Sentinel S2C optical files in backend/uploads/satellite (>10MB each)
    sat_large = glob.glob('backend/uploads/satellite/sentinel_S2C_44QMD_*.jpg')
    for f in sat_large:
        sz = os.path.getsize(f)
        os.remove(f)
        reclaimed_bytes += sz
        removed_items.append((f, sz))

    # 2. Duplicate extracted image directories in scratch
    scratch_dirs = [
        'scratch/extracted_eval_images',
        'scratch/test6_eval_images'
    ]
    for d in scratch_dirs:
        if os.path.exists(d):
            sz = sum(os.path.getsize(os.path.join(root, f)) for root, _, files in os.walk(d) for f in files)
            shutil.rmtree(d)
            reclaimed_bytes += sz
            removed_items.append((d, sz))

    # 3. Old training and validation cache in experimental_flood_segmentation (keeping heldout test chips!)
    train_cache = 'evidence_audit_20261018_124600/experimental_flood_segmentation_unet_20261019_230000/data_cache/train'
    valid_cache = 'evidence_audit_20261018_124600/experimental_flood_segmentation_unet_20261019_230000/data_cache/valid'
    for c in [train_cache, valid_cache]:
        if os.path.exists(c):
            sz = sum(os.path.getsize(os.path.join(root, f)) for root, _, files in os.walk(c) for f in files)
            shutil.rmtree(c)
            reclaimed_bytes += sz
            removed_items.append((c, sz))

    # 4. Redundant .bak and snapshot files across the codebase
    bak_files = []
    for root, _, files in os.walk('.'):
        if '.git' in root or '.venv' in root:
            continue
        for f in files:
            if ('.bak' in f.lower() or f.endswith('~') or f.endswith('.orig') or 
                'snapshot_20261021' in f or f == 'test_isolated_e2e.db' or
                (root == '.' and f == 'agriguard.db' and os.path.getsize(f) == 0) or
                (root == '.' and f == 'search_unet_paths.txt')):
                fp = os.path.join(root, f)
                bak_files.append(fp)

    for f in bak_files:
        if os.path.exists(f):
            sz = os.path.getsize(f)
            os.remove(f)
            reclaimed_bytes += sz
            removed_items.append((f, sz))

    print(f"=== CLEANUP COMPLETE ===")
    print(f"Total items removed: {len(removed_items)}")
    print(f"Total disk space reclaimed: {reclaimed_bytes / (1024*1024):.2f} MB ({reclaimed_bytes / (1024*1024*1024):.3f} GB)")
    
    # Save log of removed items
    with open('datasets/real_data_validation/cleanup_log.txt', 'w', encoding='utf-8') as log:
        log.write(f"AgriGuard Project Cleanup Log\n")
        log.write(f"Total space reclaimed: {reclaimed_bytes / (1024*1024):.2f} MB\n\n")
        for item, sz in removed_items:
            log.write(f"{item} : {sz / 1024:.1f} KB\n")

if __name__ == '__main__':
    clean_project()
