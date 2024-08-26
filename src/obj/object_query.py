class QueryParams:
    def __init__(
            self, page_size, /,
            min_id=0,
            modified_gte=0,
            modified_lt=0,
            has_del=0,
            ids="",
            fields="",
            page_no=1,
            **kwargs
    ):
        self._page_size = page_size
        self._min_id = min_id
        self._modified_gte = modified_gte
        self._modified_lt = modified_lt
        self._has_del = has_del
        self._ids = ids
        self._fields = fields
        self._page_no = page_no
        self._optional = kwargs

    # --- Begin getter & setter --- #

    @property
    def page_size(self):
        return self._page_size

    @page_size.setter
    def page_size(self, value):
        self._page_size = value

    @property
    def min_id(self):
        return self._min_id

    @min_id.setter
    def min_id(self, value):
        self._min_id = value

    @property
    def modified_gte(self):
        return self._modified_gte

    @modified_gte.setter
    def modified_gte(self, value):
        self._modified_gte = value

    @property
    def modified_lt(self):
        return self._modified_lt

    @modified_lt.setter
    def modified_lt(self, value):
        self._modified_lt = value

    @property
    def has_del(self):
        return self._has_del

    @has_del.setter
    def has_del(self, value):
        self._has_del = value

    @property
    def ids(self):
        return self._ids

    @ids.setter
    def ids(self, value):
        self._ids = value

    @property
    def fields(self):
        return self._fields

    @fields.setter
    def fields(self, value):
        self._fields = value

    @property
    def page_no(self):
        return self._page_no

    @page_no.setter
    def page_no(self, value):
        self._page_no = value

    @property
    def optional(self):
        return self._optional

    @optional.setter
    def optional(self, value):
        self._optional = value

    # --- End getter & setter --- #

    @property
    def required(self):
        return dict(page_size=self._page_size, **self._optional)

    @property
    def paging_with_page_no(self):
        return dict(page_size=self._page_size, page_no=self._page_no, **self._optional)

    @property
    def paging_with_min_id(self):
        return dict(page_size=self._page_size, min_id=self._min_id, **self._optional)

    @property
    def paging_with_modified_gte(self):
        return dict(page_size=self._page_size, modified_gte=self._modified_gte, **self._optional)

    @property
    def paging_with_has_del(self):
        return dict(page_size=self._page_size, modified_gte=self._modified_gte, has_del=1, **self._optional)

    @property
    def page_with_modified_gte_and_lt(self):
        return dict(
            page_size=self._page_size, modified_gte=self._modified_gte, modified_lt=self.modified_lt, **self._optional)

    @property
    def full(self):
        full_params = {k.replace('_', '', 1): v for k, v in self.__dict__.items()}
        full_params.pop("optional")
        return full_params | self._optional


class AdminQueryParams:
    def __init__(self, page, max_rows, /, is_internal=0, **kwargs):
        self._page = page
        self._max_rows = max_rows
        self._is_internal = is_internal
        self._optional = kwargs

    # --- Begin getter & setter --- #

    @property
    def page(self):
        return self._page

    @page.setter
    def page(self, value):
        self._page = value

    @property
    def max_rows(self):
        return self._max_rows

    @max_rows.setter
    def max_rows(self, value):
        self._max_rows = value

    @property
    def is_internal(self):
        return self._is_internal

    @is_internal.setter
    def is_internal(self, value):
        self._is_internal = value

    @property
    def optional(self):
        return self._optional

    @optional.setter
    def optional(self, value):
        self._optional = value

    # --- End getter & setter --- #

    @property
    def required(self):
        return dict(page=self._page, max_rows=self._max_rows, **self._optional)

    @property
    def get_is_internal(self):
        return dict(page=self._page, max_rows=self._max_rows, is_internal=self._is_internal, **self._optional)
