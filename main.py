import datetime

from urllib import request, parse
from pathlib import Path

from rapidfuzz import process, fuzz
from bs4 import BeautifulSoup

bs = BeautifulSoup()

BASE_URL = 'https://maps.ddnet.org/'
MAPS_DIR = Path.home() / '.local/share/ddnet/maps'
USER_AGENT = {'User-Agent': 'Mozilla/5.0'}

def parse_maps() -> tuple[list[tuple[str, str]], list[str]]:
    req = request.Request(BASE_URL, headers=USER_AGENT)
    with request.urlopen(req) as response:
        html = response.read().decode('utf-8', errors='ignore')
    
    soup = BeautifulSoup(html, 'html.parser')
        
    maps = []

    for link in soup.find_all('a'):
        href = link.get('href')
        
        if isinstance(href, str) and href.endswith('.map'):
            map_name = parse.unquote(href)
            
            metadata = link.next_sibling
            date_str = 'Unknown'
            
            if isinstance(metadata, str):
                parts = metadata.strip().split()
                if len(parts) >= 2:
                    date_str = f'{parts[0]} {parts[1]}'
        
            maps.append((map_name, date_str))

    map_names = [item[0] for item in maps]

    print('maps parsed!')
    
    return (maps, map_names)

def search(map_name: str, map_names: list[str], limit: int) -> list[tuple[str, float, int]]:
    results = process.extract(
        map_name,
        map_names,
        scorer=fuzz.WRatio,
        limit=limit
    )
    
    return results

def choose_map(results: list[tuple[str, float, int]], metadata_list: list) -> str:
    if not results:
        print('no matches found.')
        return ''

    for i, (name, score, idx) in enumerate(results):
        info = metadata_list[idx]
        
        if isinstance(info, tuple):
            date = info[1]

        elif isinstance(info, Path):
            mtime = info.stat().st_mtime
            date = datetime.datetime.fromtimestamp(mtime).strftime('%d-%b-%Y %H:%M')

        else:
            date = 'unknown'
            
        print(f'[{i+1}] {name} | {date}')
    
    max_idx = len(results)
    
    while True:
        idx_input = input(f'\nenter index (1-{max_idx}) or "q" to cancel: ')
        if idx_input.lower() == 'q':
            return ''
        
        if not idx_input.isdigit():
            continue
        
        index = int(idx_input)
        if 1 <= index <= max_idx:
            break

        print(f'invalid index! please choose between 1 and {max_idx}')

    return results[index-1][0]

def main():
    maps, map_names = parse_maps()

    while True:
        cmd = input('\ncommand (install [map name] [limit] / manage [map name] [limit] / q (quit)) > ')
        
        if not cmd:
            continue
        
        cmd_split = cmd.strip().split()
        action = cmd_split[0]
        args = cmd_split[1:]
        
        if action == 'install':
            if len(args) < 2:
                print('usage: install [map name] [limit]')
                continue
            
            map_name = ' '.join(args[:-1])
            limit = args[-1]
            
            if not limit.isdigit():
                print('[limit] must be a number!')
                continue
            
            results = search(map_name, map_names, int(limit))
            name = choose_map(results, maps)
            
            if not name:
                continue
            
            path = MAPS_DIR / name

            path.parent.mkdir(parents=True, exist_ok=True)

            try:
                request.urlretrieve(BASE_URL + parse.quote(name), path)
                
                print(f'{name} was successfully installed into {path}!')
            except Exception as e:
                print(f'error while downloading: {e}')
        elif action == 'manage':
            if len(args) < 2:
                print('usage: manage [map name] [limit]')
                continue
            
            map_name = ' '.join(args[:-1])
            limit = args[-1]
            
            if not limit.isdigit():
                print('[limit] must be a number!')
                continue
                
            maps_path = MAPS_DIR
            local_maps = list(maps_path.glob('*.map'))
            
            results = search(map_name, [i.name for i in local_maps], int(limit))
            name = choose_map(results, local_maps)
            
            if not name:
                continue
            
            path = maps_path / name

            map_cmd = input('what to do with map (remove / rename [name]): ')
            
            if not map_cmd:
                continue
            
            map_cmd_split = map_cmd.strip().split()
            map_action = map_cmd_split[0]
            map_args = map_cmd_split[1:]
            
            if map_action == 'remove':
                path.unlink()
                print(f'{name} was successfully removed!')

            elif map_action == 'rename':
                if not map_args:
                    print('usage: rename [name]')
                    
                new_name = ' '.join(map_args)
                if not new_name.endswith('.map'):
                    new_name += '.map'
                
                path.rename(maps_path / new_name)
                
                print(f'{name} was successfully renamed to {new_name}!')
        
        elif action == 'q':
            print('bye bye!')
            quit(0)

if __name__ == '__main__':
    main()
