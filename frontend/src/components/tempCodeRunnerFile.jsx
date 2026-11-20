const satelliteImages = Object.entries(scanData?.satellite?.overlays || {})
    .filter(([, url]) => typeof url === 'string' && url.length > 0);
  const floodMaskUrl = scanData?.satellite?.land_analysis?.flood_model?.mask_image_url;
  const previewEntries = [
    ...satelliteImages,
    ...(typeof floodMaskUrl === 'string' && floodMaskUrl ? [['flood_model_mask', floodMaskUrl]] : [])
  ];