class File:
    file_id: str
    date: str
    country: str
    city: str
    item: str
    media_type: str
    filename: str

    def __init__(self):
        self.file_id = None
        self.date = None
        self.country = None
        self.city = None
        self.item = None
        self.media_type = None
        self.filename = None
    
    def set_basic_attr(
        self,
        file_id: str,
        date: str,
        country: str,
        city: str,
        item: str,
        media_type: str,
        filename: str
    ):
        self.file_id = file_id
        self.date = date
        self.country = country
        self.city = city
        self.item = item
        self.media_type = media_type
        self.filename = filename

