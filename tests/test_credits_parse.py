import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/asset_import'))
import credits_parse as cp
import credits_audit as ca

def block(chs,cid,kind,index=0):
    return [b for c in chs if c['id']==cid for b in c['blocks'] if b['k']==kind][index]

class Parse(unittest.TestCase):
    def test_sources_pass_the_audit_and_output_is_fresh(self):
        self.assertEqual([],cp.audit(ROOT))
        self.assertEqual((ROOT/'game/content/credits.lua').read_text(),cp.build(ROOT))

    def test_table_rows_become_cards_with_header_labels(self):
        blocks=cp.parse_markdown('| Pack | Creator | Source |\n| --- | --- | --- |\n| Car Kit | Kenney | `a/b.glb`, https://x.y |\n')
        self.assertEqual([{'k':'card','kick':'Pack','t':'Car Kit','f':[{'l':'Creator','v':'Kenney'},{'l':'Source','v':'a/b.glb, https://x.y'}]}],blocks)

    def test_bad_table_row_survives_as_paragraph(self):
        blocks=cp.parse_markdown('| A | B |\n| --- | --- |\n| only one |\n')
        self.assertEqual([{'k':'para','t':'only one'}],blocks)

    def test_key_value_run_with_bullets_and_heading_title(self):
        text='## Pack\n\nCreator: Someone\nSHA256: `abc`\nNo archive members.\nRuntime outputs:\n- a/one.wav\n- a/two.wav\n'
        card=cp.parse_markdown(text)[0]
        self.assertEqual('Pack',card['t'])
        self.assertEqual({'l':'SHA256','v':'abc','s':1},card['f'][1])
        self.assertEqual({'n':'No archive members.'},card['f'][2])
        self.assertEqual(['a/one.wav','a/two.wav'],card['f'][3]['items'])

    def test_single_colon_line_stays_a_paragraph(self):
        self.assertEqual('para',cp.parse_markdown('External SFX: CC0 only. Verified today.')[0]['k'])

    def test_soundtrack_pairs_and_dated_headings(self):
        card=cp.parse_markdown('Song — assets/a/b.wav\nSHA256: `ff`\n')[0]
        self.assertEqual(('Song','assets/a/b.wav','ff'),(card['t'],card['f'][0]['v'],card['f'][1]['v']))
        head=cp.parse_markdown('### Pass (2026-10-03)')[0]
        self.assertEqual({'k':'head','l':3,'t':'Pass','d':'2026-10-03'},head)

    def test_prose_is_reflowed_and_markdown_is_stripped(self):
        para=cp.parse_markdown('Wrapped `code` and\n**bold** [site](https://a.b) text.\n')[0]
        self.assertEqual('Wrapped code and bold site (https://a.b) text.',para['t'])

    def test_unrecognized_text_is_never_dropped(self):
        text='~~x~~ <!-- c --> > q 1. a [l](u)'
        got=ca.tokens(' '.join(ca.strings(cp.parse_markdown(text))))
        self.assertFalse(ca.tokens(text)-got)

    def test_chapter_title_heading_is_not_repeated(self):
        self.assertEqual([],cp.parse_markdown('# Asset provenance\n',"ASSET PROVENANCE"))

    def test_license_modes(self):
        kenney=cp.legal_body('\r\n\tCar Kit (3.1)\r\n\r\n\t\t------\r\n\tLicense: CC0\r\n')
        self.assertEqual(['line','gap','rule','line'],[i['k'] for i in kenney])
        ofl=cp.legal_body('License: OFL-1.1\nPREAMBLE\n The goals are\nwrapped here.\n\n1) Item one\n   continues.\n')
        self.assertEqual([('line','License: OFL-1.1'),('h','PREAMBLE'),('p','The goals are wrapped here.'),('gap',None),('p','1) Item one continues.')],
            [(i['k'],i.get('t')) for i in ofl])
        notice=cp.legal_body('Title\nPublic domain dedication: https://x\nLegal code: https://y\n')
        self.assertEqual(['line']*3,[i['k'] for i in notice])

    def test_real_licenses_keep_their_shape(self):
        chs=cp.chapters(ROOT)
        legal=[b for c in chs if c['id']=='licenses' for b in c['blocks']]
        self.assertEqual(['CC0-1.0','OFL-1.1','CC0-1.0','LicenseRef-Project-Original',
            'LicenseRef-User-Supplied-Riff-Logo'],[b['t'] for b in legal])
        self.assertIn('Lukasz Dziedzic (tyPoland)',legal[1]['f'][0]['v'])
        self.assertEqual(['h']*5,[i['k'] for i in legal[1]['body'] if i['k']=='h'])

class Audit(unittest.TestCase):
    def setUp(self): self.chs=cp.chapters(ROOT)
    def errors(self,mutate):
        chs=copy.deepcopy(self.chs);mutate(chs);return ca.audit(ROOT,chs)
    def test_clean_build_has_no_errors(self): self.assertEqual([],ca.audit(ROOT,self.chs))

    def test_dropping_a_runtime_output_is_caught(self):
        def drop(chs):
            for f in block(chs,'audio','card')['f']:
                if 'items' in f: f['items'].pop();return
        self.assertTrue(any('lost words' in e for e in self.errors(drop)))

    def test_dropping_a_field_is_caught(self):
        self.assertTrue(any('lost words' in e for e in self.errors(lambda chs:block(chs,'provenance','card')['f'].pop(0))))

    def test_changed_creator_name_is_caught(self):
        def edit(chs):
            f=block(chs,'provenance','card')['f'][0];f['v']=f['v'].replace('Kenney','Kenny')
        self.assertTrue(any('lost words' in e for e in self.errors(edit)))

    def test_removed_license_word_is_caught(self):
        def edit(chs):
            legal=block(chs,'licenses','legal',1)
            for item in legal['body']:
                if item.get('t','').startswith('The goals'): item['t']=item['t'].replace('goals','')
        self.assertTrue(any('license text changed' in e for e in self.errors(edit)))

    def test_raw_markdown_is_caught(self):
        self.assertTrue(any('raw markdown' in e for e in self.errors(lambda chs:chs[1]['blocks'].append({'k':'para','t':'see `x`'}))))
        self.assertTrue(any('raw markdown' in e for e in self.errors(lambda chs:chs[1]['blocks'].append({'k':'para','t':'| --- | --- |'}))))

    def test_glyph_missing_from_the_label_font_is_caught(self):
        self.assertTrue(any('glyphs missing' in e for e in self.errors(lambda chs:chs[1]['blocks'].append({'k':'para','t':'next →'}))))

    def test_removed_registry_creator_is_caught(self):
        def edit(chs):
            legal=block(chs,'licenses','legal',2);legal['f'][0]['v']=legal['f'][0]['v'].replace('kyles','')
        self.assertTrue(any('registry creator missing' in e for e in self.errors(edit)))

    def test_lost_people_text_is_caught(self):
        self.assertTrue(any('people page' in e for e in self.errors(lambda chs:chs[0]['blocks'].pop(1))))

if __name__=='__main__': unittest.main()
