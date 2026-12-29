'''
    Converter helper for geojson and js
'''
import sys
import json
import requests

class League:
    '''
        League object
    '''
    def __init__(
                self,
                name,
                coordinates,
                *,
                country = None,
                disbanded=False,
                wftda_exclusive=False,
                juniors=False,
                juniors_exclusive=False,
                link = None,
                link_2 = None,
                fts_link = None,
                logo_path = None,

                fts_rank = None,
                year_established = None,
                year_disbanded = None,
            ):
        self.name = name
        self.coordinates = coordinates
        self.country = country
        self.disbanded = disbanded
        self.juniors = juniors
        self.juniors_exclusive = juniors_exclusive
        self.wftda_exclusive = wftda_exclusive

        self.link = link 
        self.link_2 = link_2 
        self.fts_link = fts_link
        self.logo_path = logo_path

        self.fts_rank = fts_rank
        self.year_established = year_established
        self.year_disbanded = year_disbanded


    @staticmethod
    def from_coordinate_json(obj):
        name = obj['properties']['name']
        coordinates = obj['geometry']['coordinates']

        country = obj['properties'].get('country', None)

        disbanded = obj['properties'].get('disbanded', None)
        wftda_exclusive = obj['properties'].get('wftda_exclusive', None)

        juniors = obj['properties'].get('juniors', None)
        juniors_exclusive = obj['properties'].get('juniors_exclusive', None)

        link = obj['properties'].get('link', None)
        fts_link = obj['properties'].get('fts_link', None)
        country = obj['properties'].get('country', None)
        logo_path = obj['properties'].get('logo_path', None)
        
        return League(
            name, coordinates,
            disbanded=disbanded,
            wftda_exclusive = wftda_exclusive,
            juniors = juniors,
            juniors_exclusive = juniors_exclusive,
            link = link,
            fts_link = fts_link,
            country = country,
            logo_path = logo_path
        )

    def update(self, other):
        '''
            Allows re-merging
        '''
        curr = self.to_dict()
        other = other.to_dict()
   
        # Build dictionary and update
        for field in other:
            if other[field] is not None:
                curr[field] = other[field]

        return self.from_dict(curr)

    def to_dict(self):
        '''
            Simple builder for json objects
        '''
        return {
            'name': self.name, 
            'coordinates': self.coordinates, 
            'country': self.country,
            'disbanded': self.disbanded, 
            'juniors': self.juniors, 
            'juniors_exclusive': self.juniors_exclusive, 
            'wftda_exclusive': self.wftda_exclusive, 
            'link': self.link, 
            'link_2': self.link_2, 
            'fts_link': self.fts_link, 
            'fts_rank': self.fts_rank, 
            'logo_path': self.logo_path,
            'year_established': self.year_established, 
            'year_disbanded': self.year_disbanded, 
        }

    @staticmethod
    def from_dict(dct):
        '''
            Wrapper around the constructor
        '''
        return League(**dct) 

    def to_json(self):

        jsn = json.dumps(self.to_dict())
        # Readability
        # Puts fields on separate lines
        substr_prefix = jsn.split('[')[0]
        substr_postfix = jsn.split(']')[1]
        

        substr_prefix = substr_prefix.replace("{\"", "{\n\t\"").replace(", ", ",\n\t").replace("}", "\n}")
        substr_postfix = substr_postfix.replace("{\"", "{\n\t\"").replace(", ", ",\n\t").replace("}", "\n}")

        return substr_prefix + str(self.coordinates) + substr_postfix

    def to_geojson(self):
        properties = self.to_dict()
        properties.pop('coordinates')
        geo = {
          "type": "Feature",
          "geometry": {
            "type": "Point",
            "coordinates": self.coordinates
            },
          "properties": properties
          }
        return json.dumps(geo)



def leagues_from_geojson(file) -> dict:
    '''
        Grabs coordinates from geojson dumps
    '''
    data = json.load(file)

    leagues = {}
    for datum in data['features']:
        league = League.from_coordinate_json(datum)
        leagues[league.name] = league 

    return leagues
       

def leagues_to_pseudo_json(leagues: dict, country=None):
    '''
        For writing to the java file
    '''
    if country is None:
        country = 'league_data'

    league_list = [league for league in leagues.values()]
    league_list.sort(key = lambda x: x.name)

    jsn = f'{country}=[{",".join([league.to_json() for league in league_list])}]'
    return jsn

def load_geojson(file_path) -> dict:
    file = open(file_path, 'r')
    leagues = leagues_from_geojson(file)
    file.close()
    return leagues

def dump_geojson(leagues, file_path):
    data = ','.join(league.to_geojson() for league in leagues.values())
    dressed = '{"type": "FeatureCollection", "features": [' + data + ']}'
    
    file = open(file_path, 'w')
    file.write(dressed)
    file.close()


def load_pseudo_json(file_path) -> dict:

    file = open(file_path, 'r') 

    raw = file.read()
    file.close()

    parsed = raw[raw.find('=') + 1:-1].replace("{\n\t\"", "{\"").replace(",\n\t", ", ").replace("\n}", "}").replace("},{", "}, {")

    lst = json.loads(parsed) 

    leagues = {} 
    for element in lst: 
        league = League.from_dict(element)
        leagues[league.name] = league 
    return leagues

def dump_pseudo_json(leagues, file_path):
    ps = leagues_to_pseudo_json(leagues)
    file = open(file_path, 'w')
    file.write(ps)
    file.close()


def synch_logos(leagues: dict):
    for league in leagues.values():
        if league.logo_path is None and league.fts_link is not None:
            print("Fetching Logo: ", league.name)
            logo_from_fts(league)
    return

def logo_from_fts(league):
    try:
        base_path = 'https://www.flattrackstats.com/media/logos/{file}'

        league_page = requests.get(league.fts_link)
        logo_file = league_page.text.split('logos/')[1].split('"')[0] 

        file = requests.get(base_path.format(file=logo_file))
        file.raw.decode_content = True

        league.logo_path = logo_file

        target_file = open(f'logos/{league.logo_path}', 'wb')
        for chunk in file.iter_content(1024):
            target_file.write(chunk)
        target_file.close()
    except:
        print("Failed to fetch logo: ", league.name)
    return


def main(args):
    if len(args) < 2:
        print("Please provide an input geojson or js file")
        return

    file_path = sys.argv[1]
    if file_path[-2:] == 'js':
        leagues = load_pseudo_json(file_path)
    elif file_path[-7:] == 'geojson':
        leagues = load_geojson(file_path)
        existing_leagues = load_pseudo_json('league_data.js')

        for league in existing_leagues:
            if league in leagues:
                leagues[league] = existing_leagues[league].update(leagues[league])

    else:
        print("Argument should be a path to a geojson or js file")
        return    

    synch_logos(leagues)

    dump_pseudo_json(leagues, 'league_data.js')
    print("Updated league_data.js")
    dump_geojson(leagues, 'data_out.geojson')
    print("Updated data_out.geojson")



if __name__ == '__main__':
    main(sys.argv)

