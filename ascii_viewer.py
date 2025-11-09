import argparse
import requests
from html.parser import HTMLParser
import html as html_mod
import sys

def normalize_char(s: str) -> str:
    """
    preserve the original characters
    """
    if not s:
        return ' '
    
    s = s.strip()
    

    mapping = {
        '‚ñà': '█',
        '‚ñÄ': '█', 
        '&nbsp;': ' ',
        '\xa0': ' ',
    }
    
    if s in mapping:
        return mapping[s]
   
    for ch in s:
        if ch.isprintable():
            return ch
    
    return ' '

class GDocTableParser(HTMLParser):
    """
     captures table data
    """
    def __init__(self):
        super().__init__()
        self.table_depth = 0
        self.tr_depth = 0
        self.td_depth = 0

        self.tables = []
        self.cur_table = []
        self.cur_row = []
        self.cur_cell = []

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table_depth += 1
            if self.table_depth == 1:
                self.cur_table = []
        elif tag == 'tr' and self.table_depth > 0:
            self.tr_depth += 1
            if self.tr_depth == 1:
                self.cur_row = []
        elif tag in ('td', 'th') and self.tr_depth > 0:
            self.td_depth += 1
            if self.td_depth == 1:
                self.cur_cell = []

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.td_depth > 0:
            self.td_depth -= 1
            if self.td_depth == 0:
                text = ''.join(self.cur_cell).strip()
                text = ' '.join(text.split())
                self.cur_row.append(text)
        elif tag == 'tr' and self.tr_depth > 0:
            self.tr_depth -= 1
            if self.tr_depth == 0:
                if self.cur_row:
                    self.cur_table.append(self.cur_row)
        elif tag == 'table' and self.table_depth > 0:
            self.table_depth -= 1
            if self.table_depth == 0:
                if self.cur_table:
                    self.tables.append(self.cur_table)

    def handle_data(self, data):
        if self.td_depth > 0:
            text = html_mod.unescape(data)
            text = text.replace('\xa0', ' ')
            self.cur_cell.append(text)

    def handle_entityref(self, name):
        if self.td_depth > 0:
            self.cur_cell.append(html_mod.unescape(f"&{name};"))

    def handle_charref(self, name):
        if self.td_depth > 0:
            self.cur_cell.append(html_mod.unescape(f"&#{name};"))

def parse_points_from_tables(tables):
    """
    Parse coordinates - assume columns are in order: x, char, y
    """
    points = []
    
    for tbl in tables:
        for row in tbl:
            if len(row) >= 3:
                try:
                    x = int(row[0])
                    ch = normalize_char(row[1])  # Use the actual character from doc
                    y = int(row[2])
                    points.append((x, y, ch))
                except (ValueError, IndexError):
                    continue
    
    return points

def render_grid_ascii(points):
    """
    Render ASCII art with proper coordinate system
    """
    if not points:
        return ""
    
 
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    

    width = max_x - min_x + 1
    height = max_y - min_y + 1
    
    print(f"Coordinate range - X: {min_x} to {max_x}, Y: {min_y} to {max_y}", file=sys.stderr)
    print(f"Grid dimensions - {width} x {height}", file=sys.stderr)
    
  
    grid = [[' ' for _ in range(width)] for _ in range(height)]
    

    for x, y, ch in points:
  
        col = x - min_x
   
        row = (max_y - min_y) - (y - min_y)
        
        if 0 <= col < width and 0 <= row < height:
            grid[row][col] = ch
            print(f"Placed '{ch}' at ({x},{y}) -> grid[{row}][{col}]", file=sys.stderr)
    
 
    lines = [''.join(row) for row in grid]
    return '\n'.join(lines)

def fetch_html(url: str) -> str:
    """Fetch HTML content"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
    }
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return r.text

def main():
    ap = argparse.ArgumentParser(
        description="ASCII Art Viewer for published Google Docs"
    )
    ap.add_argument('--url', required=True, help='Published Google Doc URL')
    
    args = ap.parse_args()

    try:
        raw_html = fetch_html(args.url)
    except requests.exceptions.RequestException as e:
        print(f"Error fetching URL: {e}", file=sys.stderr)
        sys.exit(1)

 
    parser = GDocTableParser()
    parser.feed(raw_html)


    points = parse_points_from_tables(parser.tables)
    
    if not points:
        print("No valid coordinate points found.")
        sys.exit(1)

    print(f"Found {len(points)} coordinate points", file=sys.stderr)
    
   
    art = render_grid_ascii(points)
    
    print(art)

if __name__ == '__main__':
    main()