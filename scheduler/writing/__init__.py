"""Writing the output workbook.

    output.py           write_output(): the table of contents, one create_<name>_sheet per tab
    sheet_post_schedule.py
                        the tab "Post schedule": create_post_schedule_sheet() and its helpers
    sheet_individual_schedules.py
                        the tab "Individual schedules": create_individual_schedules_sheet()
                        and its helpers
    sheet_ukpc_individual_schedules.py
                        the tab "Individual schedules (UKPC)" (in the style of UK PonyCon):
                        create_ukpc_individual_schedules_sheet() and its helpers, and the
                        team tabs: create_team_schedules_sheets()
    sheet_assignments.py
                        the hidden tab "Assignments": create_assignments_sheet(), every
                        assignment as a row, to read a schedule back in later
    sheet_summary.py    the tab "Summary": create_summary_sheet(), the summary lines and a
                        table and chart of the search progress
    colours.py          post_colours(), team_colours(): the colours of posts and teams on
                        every output tab (their own colour, else one from PALETTE);
                        fill(): a colour as the fill of a cell
    layout.py           column_width(), fit_column_width(), add_day_lines(): layout
                        helpers shared by the output tabs
"""
