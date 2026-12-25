from __future__ import annotations

import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations"))

from royal_email_ingestion import (GraphClient, IntakeRepository, IntakeError, allowed_host, body_links, validate_source, catalog_source_options, newest_catalog_message, select_source, download_link, process_message)
from wholesale_royal import PARSER_VERSION
from wholesale_royal import filename_effective_date, parse_price_list


class RoyalEmailSafetyTests(unittest.TestCase):
    def test_attachment_listing_uses_graph_supported_metadata_fields(self):
        class Response:
            status_code = 200
            def json(self): return {"value": []}

        class Session:
            def __init__(self): self.params = None
            def get(self, _url, *, params, headers, timeout):
                self.params = params
                return Response()

        session = Session()
        graph = GraphClient("tenant", "client", "secret", session=session)
        graph._token = "token"
        self.assertEqual(graph.attachments("mailbox", "message"), [])
        self.assertEqual(session.params["$select"], "id,name,contentType,size,isInline")

    def test_download_domain_requires_exact_host_or_subdomain(self):
        allowed = {"portal.royalelec.com"}
        self.assertTrue(allowed_host("portal.royalelec.com", allowed))
        self.assertTrue(allowed_host("files.portal.royalelec.com", allowed))
        self.assertFalse(allowed_host("portal.royalelec.com.evil.test", allowed))

    def test_body_links_are_extracted_without_logging_or_storage(self):
        links = body_links({"content": '<a href="https://portal.royalelec.com/d?id=secret">Download</a>'})
        self.assertEqual(links, ["https://portal.royalelec.com/d?id=secret"])

    def test_binary_csv_is_rejected(self):
        with self.assertRaises(IntakeError):
            validate_source("Royal.csv", b"ORDER,TITLE\x00bad")

    def test_filename_date_is_conservative(self):
        self.assertEqual(str(filename_effective_date("Royal Price List 2026-10-03.csv")), "2026-10-03")
        self.assertEqual(str(filename_effective_date("PRICE LISTS 9082026.xlsx")), "2026-09-08")
        self.assertEqual(
            str(filename_effective_date("Royal NN 10-05.xlsx", "2026-10-04T23:41:09Z")),
            "2026-10-05",
        )
        self.assertIsNone(filename_effective_date("unrelated-2026-10-03.csv"))

    def test_price_list_sheet_requires_exact_full_list_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            accepted = Path(directory) / "Royal NN 10-05.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Price List"
            sheet.append(["ORDER", "TITLE", "SYS", "UPC / SKU", "PRICE", "QTY", "SUB"])
            sheet.append([1, "Example Game", "Switch", "012345678905", 19.99, 5, None])
            workbook.save(accepted)
            workbook.close()
            parsed = parse_price_list(accepted, filename_reference_date="2026-10-04T23:41:09Z")

            rejected = Path(directory) / "Royal Sale 10-05.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Price List"
            sheet.append(["ITEM", "DESCRIPTION", "PRICE"])
            workbook.save(rejected)
            workbook.close()

            with self.assertRaisesRegex(ValueError, "full-list sheet and headers"):
                parse_price_list(rejected, filename_reference_date="2026-10-04T23:41:09Z")

        self.assertEqual(parsed["status"], "completed")
        self.assertEqual(parsed["effective_date"], "2026-10-05")
        self.assertEqual(parsed["date_source"], "supplier_filename")

    def test_current_royal_layout_accepts_order_total_before_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Royal NN Price_List_10-07.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "PRICE LIST"
            sheet.append(["ORDER TOTAL:", None, None, None, None, None, "=SUM(G3:G4)"])
            sheet.append(["ORDER", "TITLE", "SYS", "UPC/SKU", "PRICE", "QTY", "SUB"])
            sheet.append([None, "Example Game", "Switch", "012345678905", 19.99, "144+", '=IF(A3="","",A3*E3)'])
            workbook.save(path)
            workbook.close()

            parsed = parse_price_list(path, filename_reference_date="2026-10-06T23:36:54Z")

        self.assertEqual(parsed["status"], "completed")
        self.assertEqual(parsed["effective_date"], "2026-10-07")
        self.assertEqual(parsed["date_source"], "supplier_filename")
        self.assertEqual(parsed["summary"]["rows_imported"], 1)
        self.assertEqual(parsed["products"][0]["normalized_identifier"], "012345678905")

    def test_csv_uses_existing_royal_normalization(self):
        content = "ORDER,TITLE,SYS,UPC / SKU,PRICE,QTY,SUB\n1,Example Game,Switch,012345678905,19.99,5,\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Royal Price List 2026-10-03.csv"
            path.write_text(content, encoding="utf-8")
            parsed = parse_price_list(path)
        self.assertEqual(parsed["status"], "completed")
        self.assertEqual(parsed["date_source"], "supplier_filename")
        self.assertEqual(parsed["products"][0]["normalized_identifier"], "012345678905")
        self.assertEqual(parsed["products"][0]["supplier_price"], "19.99")

class RoyalDecemberCatalogTests(unittest.TestCase):
    def message(self, ident, received="2026-12-24T00:00:00Z", subject="HAPPENING NOW", body="UPDATED PRICE LIST!!!", attached=True):
        return {"id": ident, "receivedDateTime": received, "subject": subject, "body": {"content": body},
                "hasAttachments": attached, "from": {"emailAddress": {"address": "gp@royalelec.com"}}}

    def sheet_bytes(self, day=24, bad=False):
        w = Workbook()
        s = w.active
        s.title = "Price List"
        s.append([f"ROYAL NNN PRICE LIST – December {day}"])
        if day == 24:
            s.append(["Qty ", "Platform", "UPC / SKU", "Qty", "Description", "Price", "Subtotal", None, "Alert"])
            s.append([7, "SWITCH 2", "850070166515", 18, "SW2 Absolum", 40 if not bad else "=1+2", "=A3*F3", None, None])
            s.append([None, None, None, None, None, "TOTALS", "=SUM(G3:G3)"])
        else:
            s.append(["Alert", "Platform", "UPC / SKU", "Qty", "Description", "Exclusive", "Qty ", "Subtotal"])
            s.append([None, "SWITCH 2", "850070166515", 18, "SW2 Absolum", 40, 7, "=G3*F3"])
            s.append(["TOTALS", None, None, None, None, None, None, "=SUM(H3:H3)"])
        b=BytesIO()
        w.save(b)
        w.close()
        return b.getvalue()

    def test_exact_december_layouts_and_footer(self):
        with tempfile.TemporaryDirectory() as d:
            for day in (23, 24):
                p=Path(d)/f"Royal NN Price List 12-{day}-2026.xlsx"
                p.write_bytes(self.sheet_bytes(day))
                q=parse_price_list(p,filename_reference_date=f"2026-12-{day}T00:00:00Z")
                self.assertEqual(q["status"],"completed")
                self.assertEqual(q["summary"]["rows_imported"],1)
                row=q["products"][0]
                self.assertEqual((row["availability_min"],row["supplier_price"],row["source_row_numbers"]), (18,"40.00",[3]))
                self.assertEqual(q["effective_date"],f"2026-12-{day}")
            opaque=Path(d)/"download.xlsx"
            opaque.write_bytes(self.sheet_bytes())
            q=parse_price_list(opaque,filename_reference_date="2026-12-24T00:00:00Z")
            self.assertEqual(q["effective_date"],"2026-12-24")
            self.assertEqual(q["date_source"],"supplier_document")
            opaque.write_bytes(self.sheet_bytes(bad=True))
            self.assertEqual(parse_price_list(opaque,filename_reference_date="2026-12-24T00:00:00Z")["status"],"rejected")
            promo=Path(d)/"Royal NN Price List 12-24-2026.xlsx"
            w=Workbook();s=w.active;s.title="Price List";s.append(["PROMOTION ONLY"])
            s.append(["Qty ","Platform","UPC / SKU","Qty","Description","Price","Subtotal",None,"Alert"])
            s.append([7,"SWITCH 2","850070166515",18,"SW2 Absolum",40,None,None,None])
            w.save(promo);w.close()
            with self.assertRaisesRegex(ValueError,"full-list"):
                parse_price_list(promo)

    def test_flexible_header_aliases_moved_columns_and_header_row(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Royal NN Price List 12-24-2026.xlsx"
            w=Workbook();s=w.active;s.title="Royal Catalog"
            s.append([None,"ROYAL ELECTRONICS PRICE LIST – December 24"])
            s.append(["Supplier metadata"]);s.append([]);s.append(["Notice"])
            s.append(["Alert","  Wholesale  Price ","ORDER QTY"," Product Description ","UPC/SKU"," Available  Quantity ","Console","Line Total"])
            s.append(["HOT",40,7,"SW2 Absolum","850070166515",18,"SWITCH 2","=C6*B6"])
            w.save(p);w.close()
            q=parse_price_list(p,filename_reference_date="2026-12-24T00:00:00Z")
            self.assertEqual(q["status"],"completed")
            row=q["products"][0]
            self.assertEqual((row["raw_title"],row["raw_system"],row["raw_identifier"],row["supplier_price"],
                              row["availability_min"],row["source_row_numbers"]),
                             ("SW2 Absolum","SWITCH 2","850070166515","40.00",18,[6]))

    def test_permuted_duplicate_qty_mapped_by_subtotal_formula_not_position(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Royal NN Price List 12-24-2026.xlsx"
            work=Workbook();s=work.active;s.title="Price List"
            s.append(["ROYAL NNN PRICE LIST – December 24"]);s.append([]);s.append([])
            s.append(["Platform","Qty","Description","Price","UPC / SKU","Qty","Subtotal"])
            s.append(["SWITCH 2",18,"SW2 Absolum",40,"850070166515",7,"=F5*D5"])
            s.append(["PS5",33,"P5 Example",22,"050000000001",8,"=D6*F6"])
            work.save(p);work.close()
            q=parse_price_list(p)
            self.assertEqual(q["status"],"completed")
            self.assertEqual([x["availability_min"] for x in q["products"]],[18,33])
            for formula in (None,"=B6*D6"):
                from openpyxl import load_workbook
                work=load_workbook(p);s=work.active
                s["G6"]=formula
                if formula is None:s["G5"]=None
                else:s["G5"]="=F5*D5"
                work.save(p);work.close()
                with self.assertRaisesRegex(ValueError,"Ambiguous|Conflicting"):
                    parse_price_list(p)

    def test_flexible_header_rejects_duplicate_or_missing_essential_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"Royal NN Price List 12-24-2026.xlsx"
            for headers in (["Description","Game Title","System","UPC","Unit Price","Availability"],
                            ["Title","Platform","UPC","Unit Price","Order Qty"],
                            ["Title","Platform","UPC","Price","Wholesale Price","Stock Qty"]):
                w=Workbook();s=w.active;s.title="Price List";s.append(["ROYAL NNN PRICE LIST – December 24"])
                s.append(headers);s.append(["test"]*len(headers));w.save(p);w.close()
                with self.assertRaisesRegex(ValueError,"Ambiguous|Required"):
                    parse_price_list(p)

    def test_newest_catalog_date_excludes_greeting_promo_and_older_catalog(self):
        g=MagicMock()
        files={"latest":[{"name":"JUST IN & PRICE DROPS!!! 12-24.xlsx"},{"name":"Royal NN Price List 12-24-2026.xlsx"}],
               "older":[{"name":"Royal NN Price List 12-23-2026.xlsx"}],
               "promo":[{"name":"PS4 & PS5 SALE 12-25.xlsx"}]}
        g.attachments.side_effect=lambda _mail,id:files.get(id,[])
        msgs=[self.message("older","2026-12-25T07:00:00Z"), self.message("latest"),
              self.message("greeting","2026-12-25T10:00:00Z","MERRY CHRISTMAS","Best wishes",False),
              self.message("promo","2026-12-25T08:00:00Z","SALE","SALE")]
        selected, options=newest_catalog_message(g,msgs)
        self.assertEqual(selected["id"],"latest")
        self.assertEqual(len(options[0]),1)
        g.attachment_bytes.return_value=self.sheet_bytes()
        source=select_source(g,selected,set(),options)
        self.assertEqual(source[1],"Royal NN Price List 12-24-2026.xlsx")
        g.attachment_bytes.assert_called_once()

    def test_link_without_attachment_uses_price_list_anchor_not_newsletter_footer(self):
        g=MagicMock()
        body=('UPDATED PRICE LIST!!! <a href="https://jorcgzlab.cc.rs6.net/tn.jsp?x=123">Download List Here</a>'
              '<a href="https://audience.constantcontact.com/unsubscribe?id=abc">Unsubscribe</a>'
              '<a href="https://jorcgzlab.cc.rs6.net/tn.jsp?x=promo">Download Switch Sale</a>')
        message=self.message("link",body=body,attached=False)
        options=catalog_source_options(g,message)
        self.assertEqual(options,([],["https://jorcgzlab.cc.rs6.net/tn.jsp?x=123"]))
        with patch("royal_email_ingestion.download_link",return_value=("Royal NN Price List 12-24-2026.xlsx",self.sheet_bytes(),"files.constantcontact.com")) as dl:
            self.assertEqual(select_source(g,message,{"jorcgzlab.cc.rs6.net","files.constantcontact.com"},options)[0],"secure_link")
            dl.assert_called_once_with(options[1][0],{"jorcgzlab.cc.rs6.net","files.constantcontact.com"})
        promo=self.message("promo",body='<a href="https://jorcgzlab.cc.rs6.net/tn.jsp?x=promo">Download List Here</a>',attached=False)
        self.assertEqual(catalog_source_options(g,promo),([],[]))

    def test_redirect_to_only_observed_file_host(self):
        class Reply:
            def __init__(self,status,headers,content=b""):
                self.status_code=status;self.headers=headers;self.content=content
            def iter_content(self,_n):
                yield self.content
        session=MagicMock()
        allowed={"jorcgzlab.cc.rs6.net","files.constantcontact.com"}
        initial="https://jorcgzlab.cc.rs6.net/tn.jsp?secret=x"
        dest="https://files.constantcontact.com/example/list.xlsx"
        session.get.side_effect=[Reply(302,{"Location":dest}),Reply(200,{"Content-Disposition":'attachment; filename="Royal NN Price List 12-24-2026.xlsx"'},self.sheet_bytes())]
        result=download_link(initial,allowed,session)
        self.assertEqual((result[0],result[2]),("Royal NN Price List 12-24-2026.xlsx","files.constantcontact.com"))
        self.assertEqual(session.get.call_count,2)
        session.reset_mock();session.get.side_effect=[Reply(302,{"Location":"https://example.com/bad.xlsx"})]
        with self.assertRaisesRegex(IntakeError,"not approved"):
            download_link(initial,allowed,session)
        self.assertEqual(session.get.call_count,1)

    def test_queue_reads_beyond_supabase_max_rows(self):
        client=MagicMock()
        repo=IntakeRepository(client)
        repo.wholesale=MagicMock()
        repo.wholesale.active_work_product_ids.return_value=set()
        repo.wholesale.create_targeted_enrichment_run.return_value={"enrichment_run_id":"run"}
        observations=client.table.return_value.select.return_value.eq.return_value.order.return_value.range
        expected=[{"observation_id":f"o{i:04d}","supplier_product_id":f"p{i:04d}"} for i in range(1087)]
        def page(start,end):
            result=MagicMock()
            result.execute.return_value.data=expected[start:end+1]
            return result
        observations.side_effect=page
        matches=client.table.return_value.select.return_value.eq.return_value.in_
        matches.return_value.execute.return_value.data=[]
        matches.return_value.range.return_value.execute.return_value.data=[]
        self.assertEqual(repo.queue_downstream("royal","import"),"run")
        args=repo.wholesale.create_targeted_enrichment_run.call_args.args
        self.assertEqual(len(args[2]),1087)
        self.assertEqual(observations.call_count,3)

    def test_latest_previous_parser_failure_retries_once(self):
        g=MagicMock(); r=MagicMock(); m=self.message("current")
        r.checkpoint.return_value={"ingestion_id":"current","status":"failed","error_code":"validation_failed","error_summary":"old parser","attempt_count":1}
        r.has_newer_completed_catalog.return_value=False
        r.wholesale.latest_import_for_date.return_value=None
        r.wholesale.apply_import.return_value={"import_id":"new"}
        r.supplier.return_value={"supplier_id":"royal"}
        with patch("royal_email_ingestion.select_source",return_value=("attachment","Royal NN Price List 12-24-2026.xlsx",self.sheet_bytes(),None)):
            self.assertEqual(process_message(g,r,m,set()),"completed")
        r.wholesale.apply_import.assert_called_once()
        self.assertEqual(r.update.call_args_list[-1].args[1]["status"],"completed")
        r.reset_mock()
        r.checkpoint.return_value={"ingestion_id":"current","status":"failed","error_code":"validation_failed","error_summary":f"new parser [{PARSER_VERSION}]","attempt_count":2}
        self.assertEqual(process_message(g,r,m,set()),"failed")
        r.wholesale.apply_import.assert_not_called()



if __name__ == "__main__":
    unittest.main()
