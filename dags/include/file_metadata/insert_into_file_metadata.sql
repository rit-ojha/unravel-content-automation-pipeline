INSERT OR REPLACE INTO file_metadata (
    file_id, date, country, city, item, filename, media_type, extension, file_size,
    width, height, created_time,
    camera_make, camera_model, gps_latitude, gps_longitude,
    duration_ms, batch_id, destination_path, processed_at
) VALUES (
    :file_id, :date, :country, :city, :item, :filename, :media_type, :extension, :file_size,
    :width, :height, :created_time,
    :camera_make, :camera_model, :gps_latitude, :gps_longitude,
    :duration_ms, :batch_id, :destination_path, :processed_at
)