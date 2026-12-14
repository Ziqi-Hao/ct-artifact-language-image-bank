import tempfile
import unittest
from pathlib import Path

from audit_data import audit, np, Image, pydicom
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name)

    def test_missing(self):
        result = audit(self.raw / "absent")
        self.assertIsNone(result["distributions"])
        self.assertIsNone(result["complete_group_key"])

    def test_dicom(self):
        ds = pydicom.Dataset()
        ds.file_meta = pydicom.dataset.FileMetaDataset()
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        ds.SOPClassUID = CTImageStorage
        ds.SOPInstanceUID = "1.2.3.4"
        ds.Modality = "CT"
        ds.PatientID = "private-id"
        ds.SeriesInstanceUID = "1.2.3"
        ds.RescaleSlope, ds.RescaleIntercept = 2, -1024
        ds.set_pixel_data(np.array([[0, 2100]], dtype=np.uint16), "MONOCHROME2", 16)
        ds.save_as(self.raw / "slice", enforce_file_format=True)
        result = audit(self.raw)
        self.assertEqual(result["ranges"]["HU"], [-1024, 3176])
        self.assertEqual(result["unique_patients"], 1)
        self.assertNotIn("private-id", str(result))

    def test_groups(self):
        a = np.array([[0,255]], dtype=np.uint8)
        Image.fromarray(a).save(self.raw / "a.png")
        np.save(self.raw / "b.npy", a)
        (self.raw / "labels.csv").write_text(
            "path,patient_id,series_id,instance_number,split,artifact,severity,snr_1,snr_2,snr_3\n"
            "a.png,p,s,1,train,metal,3,1,2,3\nb.npy,p,s,3,test,metal,2,1,2,3\n")
        result = audit(self.raw)
        self.assertNotIn("HU", result["ranges"])
        self.assertEqual(result["cross_split_groups"], {"patient_id":1,"series_id":1})
        self.assertEqual(result["series_gap_or_duplicate"], 1)
        self.assertEqual(result["distributions"]["artifact"], {"metal":2})
        self.assertEqual(result["distributions"]["snr_3"], {"3":2})


if __name__ == "__main__":
    unittest.main()
