import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.jonthon_data.report_names import parse_report_name, classify_aliases, Artifact
class TestReportNames(unittest.TestCase):
    def test_aliases(self):
        for market,kind,node,ext in [("US","Report","20261231T1700_ET","md"),("US","R9-Evidence","20261231T1700_ET","json"),("ASIA","Report","20270101T0930_JST","md"),("ASIA","R9-Evidence","MANUAL-20261224T135126Z","json"),("Daily","Report","20261231-2100-BJT","md"),("Daily","Evidence","20261231-2100-BJT","json")]:
            a=f"Mira-{market}-{kind}-{node}.{ext}"; b=a.replace("Mira-","jonthon-",1)
            with self.subTest(a=a): self.assertIsNotNone(parse_report_name(a));self.assertEqual(parse_report_name(a),parse_report_name(b))
    def test_invalid(self):
        for name in ["other-US-Report-20261231T1700_ET.md","jonthon-US-Report-20261231T1700_ET.json","jonthon-US-Report-20261231T1700_JST.md","jonthon-ASIA-Report-20261231T1736_ET.md","jonthon-Daily-R9-Evidence-20261231-2100-BJT.json","jonthon-US-Evidence-20261231T1700_ET.json","jonthon-US-Report-20270230T1700_ET.md","jonthon-US-Report-20261231T2600_ET.md","jonthon-US-Report-MANUAL-20261231T235999Z.md","../jonthon-US-Report-20261231T1700_ET.md","jonthon-Daily-Report-20261231-2500-BJT.md"]:
            with self.subTest(name=name): self.assertIsNone(parse_report_name(name))
    def test_cluster(self):
        a="Mira-US-Report-20261231T1700_ET.md";b=a.replace("Mira-","jonthon-");k=parse_report_name(a); h="a"*64; j="b"*64
        x=Artifact(a,"id-a","0",h); y=Artifact(b,"id-b","1",h);z=Artifact(b,"id-b","2",j)
        self.assertEqual(classify_aliases([x])[k],"UNIQUE")
        self.assertEqual(classify_aliases([x,x])[k],"SAME_CONTENT")
        self.assertEqual(classify_aliases([x,y])[k],"SAME_CONTENT")
        self.assertEqual(classify_aliases([x,z])[k],"CONFLICT")
        self.assertEqual(classify_aliases([x,y,z])[k],"CONFLICT")
        for invalid in [Artifact(a,"","0",h),Artifact(a,"id",None,h),Artifact(a,"id","0","bad"),Artifact("unrecognized","id","0",h)]:
            with self.assertRaises(ValueError): classify_aliases([invalid])
        with self.assertRaises(ValueError): classify_aliases([x, Artifact("Mira-US-Report-20261230T1700_ET.md","id-a","0",h)])
if __name__=="__main__":unittest.main()
